"""module module."""

import asyncio
import json
from pathlib import Path, PurePosixPath
from typing import Annotated, Final, final
from urllib.parse import quote, urlsplit, urlunsplit

import dagger
from dagger_clients.core import Container, ReturnType, Secret
from packaging.version import Version

from ....base.module import (
    PLATFORM_DAGGER_DEFAULT,
    PlatformDaggerType,
    PlatformType,
    ProjectMetadata,
)
from ....base.utils.dagger.client import container_debian, container_git
from ....base.utils.dagger.file import TargetFile
from ....base.utils.dagger.function import SourceType
from ....base.utils.dagger.metadata import DaggerModuleMetadata
from ....base.utils.scm.github import (
    GitHubWorkflowId,
    GitHubWorkflowStepInputParameter,
    build_github_action,
    build_github_workflow_checkout_job,
    build_github_workflow_job,
)
from ....base.utils.scm.gitlab import (
    GitLabJobEnvironmentId,
    GitLabJobWhen,
    GitLabStageId,
    GitLabVariable,
    build_gitlab_job,
    build_gitlab_stage_job,
)
from ....base.utils.template import Template, TemplateFile
from ....base.utils.vcs import VCS_PRIMARY_BRANCH
from ...context import DistributionPackage, SDKClientModuleInitContextDirectory
from ...module import ExecutionMode, SDKClientModule, SDKClientModuleInitializer
from .templates import RELEASER_JINJA_ENVIRONMENT

AuthTokenType = Secret
AuthTokenDaggerType = Annotated[
    AuthTokenType,
    dagger.Doc(
        "Authorization token with write access to the repository and its releases "
        "(GitLab tokens need the api scope)"
    ),
]
AuthUserNameType = str
AuthUserNameDaggerType = Annotated[
    AuthUserNameType,
    dagger.Doc(
        "User name sent with the authorization token (any non-empty value works with "
        "GitHub and GitLab access tokens)"
    ),
]
AUTH_USER_NAME_DAGGER_DEFAULT: Final = "x-access-token"
BranchType = str
BranchDaggerType = Annotated[
    BranchType, dagger.Doc("Branch to release from and push the release commit to")
]
VCSUserNameType = str
VCSUserNameDaggerType = Annotated[
    VCSUserNameType, dagger.Doc("VCS user name used for the release commit")
]
VCS_USER_NAME_DAGGER_DEFAULT: Final = "CI Release Bot"
VCSUserEMailType = str
VCSUserEMailDaggerType = Annotated[
    VCSUserEMailType, dagger.Doc("VCS user email used for the release commit")
]
VCS_USER_EMAIL_DAGGER_DEFAULT: Final = "ci@shiryu.dev"

type PushUrl = str
type PushUrls = list[PushUrl]

CZ_NOTHING_TO_RELEASE_EXIT_CODES: Final = frozenset({3, 21})
NOTHING_TO_RELEASE: Final = "Nothing to release"

# Any other host is assumed to be a GitLab instance.
GITHUB_HOSTNAME: Final = "github.com"
GITHUB_API_URL: Final = "https://api.github.com"


class ReleaserInitializer(SDKClientModuleInitializer):
    """ReleaserInitializer class."""

    @classmethod
    def _init_context_directory(
        cls,
        init_context_directory: SDKClientModuleInitContextDirectory,
        sdk_dagger_module_metadata: DaggerModuleMetadata,
        project_metadata: ProjectMetadata,
    ) -> SDKClientModuleInitContextDirectory:
        """Initialize and return the SDK module directory context.

        Args:
            init_context_directory: SDK module initialization directory context.
            sdk_dagger_module_metadata: Dagger module metadata.
            project_metadata: Project metadata.

        Returns:
            The updated SDK module initialization directory context.
        """
        init_context_directory = super()._init_context_directory(
            init_context_directory, sdk_dagger_module_metadata, project_metadata
        )
        sdk_module_cls = Releaser
        sdk_module_name = sdk_module_cls.name()
        sdk_module_function = sdk_module_cls.release
        # SCM
        # GitHub
        github_action = build_github_action(
            sdk_module_name,
            sdk_module_function,
            sdk_dagger_module_metadata.target_version,
        )
        init_context_directory.scm.github_actions_workflows.actions.add(github_action)
        init_context_directory.scm.github_actions_workflows.workflows[
            GitHubWorkflowId.RELEASE
        ].add(
            build_github_workflow_job(
                github_action,
                (
                    build_github_workflow_checkout_job(
                        (GitHubWorkflowStepInputParameter("fetch-depth", "0"),)
                    ),
                ),
                permissions=(("contents", "write"),),
            )
        )
        # GitLab
        gitlab_job = build_gitlab_job(
            sdk_module_name,
            sdk_module_function,
            variables=(
                GitLabVariable("GIT_STRATEGY", "fetch"),
                GitLabVariable("GIT_DEPTH", "0"),
            ),
        )
        init_context_directory.scm.gitlab_jobs_stages.jobs.add(gitlab_job)
        gitlab_stage_id_release = GitLabStageId.RELEASE
        init_context_directory.scm.gitlab_jobs_stages.stages[
            gitlab_stage_id_release
        ].add(
            build_gitlab_stage_job(
                gitlab_stage_id_release,
                gitlab_job,
                when=GitLabJobWhen.MANUAL,
                environment=GitLabJobEnvironmentId.PRODUCTION.value,
            )
        )
        # dependency groups
        init_context_directory.dependency_groups.add(
            sdk_module_cls,
            {
                # https://github.com/commitizen-tools/commitizen/blob/master/CHANGELOG.md#v430-2025-02-28
                # >= 4.3.0: Add uv_provider
                # https://github.com/commitizen-tools/commitizen/blob/v4.3.0/pyproject.toml#L12
                DistributionPackage("commitizen", Version("4.3.0"), Version("3.9"))
            },
        )
        return init_context_directory

    @final
    @classmethod
    def _cz_toml_template_file(cls) -> TemplateFile:
        """.cz.toml template file.

        Returns:
            The .cz.toml template file.
        """
        return TemplateFile(Path(".cz.toml"))

    @classmethod
    def _add_templates(
        cls,
        init_context_directory: SDKClientModuleInitContextDirectory,
        project_metadata: ProjectMetadata,
    ) -> None:
        """Add the files to generate to the initialization directory context.

        Called once every module has filled the context, so the templates can use the
        data of all of them.

        Args:
            init_context_directory: SDK module initialization directory context.
            project_metadata: Project metadata.
        """
        super()._add_templates(init_context_directory, project_metadata)
        # .cz.toml
        _cz_toml_template_mapping = {}
        _cz_toml_template = Template(
            RELEASER_JINJA_ENVIRONMENT,
            cls._cz_toml_template_file(),
            _cz_toml_template_mapping,
        )
        init_context_directory.templates.add(_cz_toml_template)


@dagger.object_type
class Releaser(SDKClientModule):
    """Python SDK Releaser."""

    @staticmethod
    def _initializer_cls() -> type[ReleaserInitializer]:
        """Initializer class.

        Returns:
            The initializer class.
        """
        return ReleaserInitializer

    @final
    @staticmethod
    def __normalize_to_https(raw_url: PushUrl) -> str:
        """Normalize Git remote URLs to clean HTTPS format without credentials.

        Converts legacy SCP-style SSH paths (e.g., git@domain.com:org/repo.git) to
        standard HTTPS syntax and strips any embedded username or password credentials
        from the netloc to prevent leaking secrets to disk.

        Args:
            raw_url: Raw Git remote URL extracted from repository configuration.

        Returns:
            A clean HTTPS URL string containing only scheme, host, port, and path.
        """
        clean_url = raw_url.strip()

        # Convert SCP-style SSH syntax
        # (git@host.com:org/repo.git -> https://host.com/org/repo.git)
        if clean_url.startswith("git@") and ":" in clean_url:
            host_part, path_part = clean_url[4:].split(":", 1)
            clean_url = f"https://{host_part}/{path_part}"

        parsed = urlsplit(clean_url)

        # SECURITY: Explicitly strip both username and password from netloc/authority
        # component to ensure raw remotes written to .git/config contain zero embedded
        # credentials.
        hostname = parsed.hostname or ""
        # An SSH port is not valid for HTTPS.
        keep_port = parsed.port and parsed.scheme != "ssh"
        port_suffix = f":{parsed.port}" if keep_port else ""
        clean_netloc = f"{hostname}{port_suffix}"

        return urlunsplit(
            ("https", clean_netloc, parsed.path, parsed.query, parsed.fragment)
        )

    @final
    @classmethod
    async def __get_clean_push_urls(
        cls,
        source: SourceType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> PushUrls:
        """Retrieve cleaned HTTPS Git push URLs for a project directory.

        Extracts 'origin' push URLs via Dagger and normalizes them to credential-free
        HTTPS endpoints.

        Args:
            source: Project source directory.
            platform: The container platform.
            container_security_audit_file: Container security audit file.

        Returns:
            A list of validated, credential-free HTTPS Git remote URLs.
        """
        raw_origin = await (
            (await container_git(platform, container_security_audit_file))
            .with_directory(".", source)
            .with_exec(["git", "remote", "get-url", "--all", "--push", "origin"])
            .stdout()
        )

        push_urls = [
            line.strip() for line in raw_origin.strip().splitlines() if line.strip()
        ]
        return [cls.__normalize_to_https(url) for url in push_urls]

    @final
    @staticmethod
    async def __ensure_branch_head(container: Container, branch: BranchType) -> None:
        """Ensure the checked out commit is the tip of the remote release branch.

        CI checkouts are usually in detached HEAD state (always in GitLab), so the
        current branch name can't be used. Comparing against the remote-tracking ref
        prevents releasing (and pushing to the release branch) from any other branch.

        Args:
            container: Project container.
            branch: Release branch.

        Raises:
            RuntimeError: If HEAD is not the tip of the remote release branch.
        """
        # Lists the remote branch only if it exists and points to HEAD.
        matching_ref = await container.with_exec(
            ["git", "for-each-ref", "--points-at=HEAD", f"refs/remotes/origin/{branch}"]
        ).stdout()
        if not matching_ref.strip():
            msg = f"Releases can only be made from the top of {branch}"
            raise RuntimeError(msg)

    @final
    @staticmethod
    async def __is_nothing_to_release(container: Container) -> bool:
        """Check the result of the last `cz bump` command.

        Args:
            container: Container that ran `cz bump`, accepting any exit code.

        Returns:
            `True` if there is nothing to release, `False` if the command succeeded.

        Raises:
            RuntimeError: If the command failed.
        """
        exit_code = await container.exit_code()
        if exit_code in CZ_NOTHING_TO_RELEASE_EXIT_CODES:
            return True
        if exit_code != 0:
            (stdout, stderr) = await asyncio.gather(
                container.stdout(), container.stderr()
            )
            msg = f"{stdout}{stderr}"
            raise RuntimeError(msg)
        return False

    @final
    @classmethod
    async def __bump(
        cls,
        container: Container,
        vcs_user_name: VCSUserNameType,
        vcs_user_email: VCSUserEMailType,
    ) -> tuple[Container, Version] | None:
        """Bump the project version, update the changelog, commit and tag.

        Args:
            container: Project container.
            vcs_user_name: Release commit author and committer name.
            vcs_user_email: Release commit author and committer email.

        Returns:
            A container with the release commit and tag, and the new version.

        Raises:
            RuntimeError: If version bump command execution fails.
        """
        executed_container = (
            container.with_env_variable("GIT_AUTHOR_NAME", vcs_user_name)
            .with_env_variable("GIT_AUTHOR_EMAIL", vcs_user_email)
            .with_env_variable("GIT_COMMITTER_NAME", vcs_user_name)
            .with_env_variable("GIT_COMMITTER_EMAIL", vcs_user_email)
            .with_exec(
                cls._build_uv_run_command(
                    ["cz", "bump", "--yes"], execution_mode=ExecutionMode.SCRIPT
                ),
                expect=ReturnType.ANY,
            )
        )
        if await cls.__is_nothing_to_release(executed_container):
            return None

        version_container = executed_container.with_exec(
            cls._build_uv_run_command(
                ["cz", "version", "--project"], execution_mode=ExecutionMode.SCRIPT
            )
        )
        version = Version((await version_container.stdout()).strip())
        return executed_container, version

    @final
    @classmethod
    async def __release_notes(cls, container: Container, tag: str) -> str:
        """Get the release notes of a tag from the changelog.

        Args:
            container: Container with the release tag.
            tag: The release tag.

        Returns:
            The changelog entries of the tag, without its version heading.
        """
        changelog = await container.with_exec(
            cls._build_uv_run_command(
                ["cz", "changelog", tag, "--dry-run"],
                execution_mode=ExecutionMode.SCRIPT,
            )
        ).stdout()
        _, _, notes = changelog.strip().partition("\n")
        return notes.strip()

    @final
    @staticmethod
    async def __latest_tag(container: Container) -> str | None:
        """Get the latest version tag of the checked out branch.

        Args:
            container: Project container.

        Returns:
            The tag, or `None` if there is none.
        """
        tags = await container.with_exec(
            [
                "git",
                "-c",
                "versionsort.suffix",
                "tag",
                "--list",
                "v*",
                "--merged=HEAD",
                "--sort=version:refname",
            ]
        ).stdout()
        return next(iter(tags.split()), None)

    @final
    @classmethod
    async def __push(  # noqa: PLR0913, PLR0917
        cls,
        container: Container,
        push_urls: PushUrls,
        branch: BranchType,
        tag: str,
        auth_user_name: AuthUserNameType,
        auth_token: AuthTokenType,
    ) -> None:
        """Push the release commit and tag atomically.

        Args:
            container: Container with the release commit and tag.
            push_urls: Credential-free HTTPS push URLs.
            branch: Release branch.
            tag: The release tag.
            auth_user_name: User name sent along with the token.
            auth_token: Token with write access to the repository.
        """
        # Security: the token is a Dagger secret env var, so it is masked in logs and
        # excluded from the cache key. The inline helper only references
        # $GIT_AUTH_TOKEN, so the value never reaches the process arguments,
        # .git/config, the remote URL or the disk. The empty `credential.helper=`
        # resets any configured helper (e.g. `store`) so the token can't be persisted,
        # and the helper only answers `get` requests during this push.
        # TODO: Can be improved when Dagger devs dagger.dag.Git add a non-interactive
        # feature.
        credential_helper = (
            '!f() { test "$1" = get && printf "username=%s\\npassword=%s\\n" '
            '"$GIT_AUTH_USER_NAME" "$GIT_AUTH_TOKEN"; }; f'
        )
        container = container.with_env_variable(
            "GIT_AUTH_USER_NAME", auth_user_name
        ).with_secret_variable("GIT_AUTH_TOKEN", auth_token)
        for push_url in push_urls:
            container = container.with_exec(
                [
                    "git",
                    "-c",
                    "credential.helper=",
                    "-c",
                    f"credential.helper={credential_helper}",
                    "push",
                    "--atomic",
                    push_url,
                    f"HEAD:refs/heads/{branch}",
                    f"refs/tags/{tag}",
                ]
            )
        await container.sync()

    @final
    @staticmethod
    def _build_release_request(
        push_url: PushUrl, tag: str, notes: str
    ) -> tuple[str, str, str, str]:
        """Build the requests to find and create a release in the SCM of a push URL.

        Args:
            push_url: Credential-free HTTPS push URL.
            tag: The release tag.
            notes: The release notes.

        Returns:
            The API endpoint, the authorization header prefix (the token is appended)
            the JSON payload and the URL of the release.
        """
        parsed = urlsplit(push_url)
        repository_path = parsed.path.strip("/").removesuffix(".git")
        if parsed.hostname == GITHUB_HOSTNAME:
            endpoint = f"{GITHUB_API_URL}/repos/{repository_path}/releases"
            return (
                endpoint,
                "Authorization: Bearer",
                json.dumps({"tag_name": tag, "name": tag, "body": notes}),
                f"{endpoint}/tags/{tag}",
            )
        repository_path_quote = quote(repository_path, safe="")
        endpoint = (
            f"https://{parsed.netloc}/api/v4/projects/{repository_path_quote}/releases"
        )
        return (
            endpoint,
            "PRIVATE-TOKEN:",
            json.dumps({"tag_name": tag, "name": tag, "description": notes}),
            f"{endpoint}/{tag}",
        )

    @final
    @classmethod
    async def __create_releases(  # noqa: PLR0913, PLR0917
        cls,
        push_urls: PushUrls,
        tag: str,
        notes: str,
        auth_token: AuthTokenType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> None:
        """Create the missing GitHub or GitLab releases of a pushed tag.

        Args:
            push_urls: Credential-free HTTPS push URLs.
            tag: The pushed release tag.
            notes: The release notes.
            auth_token: Token with write access to the repository releases.
            platform: The container platform.
            container_security_audit_file: Container security audit file.
        """
        container = (
            await container_debian(
                platform,
                container_security_audit_file,
                apt_packages=frozenset({"ca-certificates", "curl"}),
            )
        ).with_secret_variable("RELEASE_AUTH_TOKEN", auth_token)
        # Only creates the release if it can't be found.
        curl_command = (
            "curl --fail --silent --output /dev/null "
            '--header "$1 $RELEASE_AUTH_TOKEN" "$4" || '
            "curl --fail-with-body --silent --show-error --request POST "
            '--header "$1 $RELEASE_AUTH_TOKEN" '
            '--header "Content-Type: application/json" '
            '--data "@$2" "$3"'
        )
        for index, push_url in enumerate(push_urls):
            endpoint, authorization_header, payload, release_url = (
                cls._build_release_request(push_url, tag, notes)
            )
            payload_path = str(PurePosixPath("/tmp") / f"release-{index}.json")  # noqa: S108
            container = container.with_new_file(payload_path, payload).with_exec(
                [
                    "sh",
                    "-c",
                    curl_command,
                    "sh",
                    authorization_header,
                    payload_path,
                    endpoint,
                    release_url,
                ]
            )
        await container.sync()

    @final
    @dagger.function(
        doc="Bump version, update changelog, commit, tag, push, and release."
    )
    async def release(  # noqa: PLR0913
        self,
        auth_token: AuthTokenDaggerType,
        *,
        auth_user_name: AuthUserNameDaggerType = AUTH_USER_NAME_DAGGER_DEFAULT,
        branch: BranchDaggerType = VCS_PRIMARY_BRANCH,
        vcs_user_name: VCSUserNameDaggerType = VCS_USER_NAME_DAGGER_DEFAULT,
        vcs_user_email: VCSUserEMailDaggerType = VCS_USER_EMAIL_DAGGER_DEFAULT,
        platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT,
    ) -> str:
        """Bump version, update changelog, commit, tag, push, and release.

        Args:
            auth_token: Authorization token with write access to the repository and its
                releases.
            auth_user_name: User name sent with the authorization token.
            branch: Branch to release from and push the release commit to.
            vcs_user_name: VCS user name used for the release commit.
            vcs_user_email: VCS user email used for the release commit.
            platform: The container platform.

        Returns:
            The release tag, or an empty string if there is nothing to release

        Raises:
            RuntimeError: If release validation or version bump execution fails.
            dagger.ExecError: If pushing or creating the release fails.
        """
        source = self.source
        container_security_audit_file = await self._container_security_audit_file(
            source
        )
        exclude = []
        container, push_urls = await asyncio.gather(
            self._exec_container(source, exclude, platform),
            self.__get_clean_push_urls(source, platform, container_security_audit_file),
        )
        await self.__ensure_branch_head(container, branch)
        bump_result = await self.__bump(container, vcs_user_name, vcs_user_email)
        if bump_result is None:
            # A failed run may have pushed the tag without creating its release.
            if tag := await self.__latest_tag(container):
                notes = await self.__release_notes(container, tag.removeprefix("v"))
                await self.__create_releases(
                    push_urls,
                    tag,
                    notes,
                    auth_token,
                    platform,
                    container_security_audit_file,
                )
            return ""
        bump_container, version = bump_result
        tag = f"v{version}"
        notes = await self.__release_notes(bump_container, str(version))
        await self.__push(
            bump_container, push_urls, branch, tag, auth_user_name, auth_token
        )
        await self.__create_releases(
            push_urls, tag, notes, auth_token, platform, container_security_audit_file
        )
        return tag

    @final
    @dagger.function(doc="Run a release in dry run.")
    async def dry_run(
        self, *, platform: PlatformDaggerType = PLATFORM_DAGGER_DEFAULT
    ) -> str:
        """Run a release in dry run.

        Args:
            platform: The container platform.

        Returns:
            Output stdout from running the release dry run.

        Raises:
            RuntimeError: If the dry run fails.
        """
        exclude = []
        container = await self._exec_container(self.source, exclude, platform)
        executed_container = container.with_exec(
            self._build_uv_run_command(
                ["cz", "bump", "--dry-run", "--yes"],
                execution_mode=ExecutionMode.SCRIPT,
            ),
            expect=ReturnType.ANY,
        )
        await self.__is_nothing_to_release(executed_container)
        return await executed_container.stdout()


sdk_module: Final = Releaser
