"""test_releaser module."""

import platform

import json
from typing import Final

import dagger
import pytest
from dagger_clients.core import core
from packaging.version import Version
from unit.shiryu.client.modules.common import (
    PLATFORM_DEFAULT,
    Paths,
    commit_command,
    new_project,
    run_commands,
)
from unit.shiryu.client.modules.init import (
    TestCaseInit,
    build_test_cases_init,
    init_paths,
)

from shiryu.base.module import SCMType
from shiryu.base.utils.dagger.function import ProjectNameType
from shiryu.base.utils.scm.common import SCM
from shiryu.client.modules.releaser.module import (
    VCS_USER_EMAIL_DAGGER_DEFAULT,
    VCS_USER_NAME_DAGGER_DEFAULT,
    Releaser,
)

ORIGIN_COMMAND: Final = [
    "git",
    "remote",
    "add",
    "origin",
    "https://github.com/owner/repo.git",
]


def releaser_init_paths(project_name: ProjectNameType, scm: SCMType) -> Paths:
    """Get releaser initializer paths.

    Args:
        project_name: Project name.
        scm: Project Source Code Management (SCM) list to be targeted or configured.

    Returns:
        The releaser initializer paths.
    """
    return (
        *(".cz.toml",),
        *((".gitlab/jobs/.releaser_release.yml",) if SCM.GITLAB in scm else ()),
        *(
            (
                ".github/actions/",
                ".github/actions/releaser_release/",
                ".github/actions/releaser_release/action.yml",
            )
            if SCM.GITHUB in scm
            else ()
        ),
    )


TEST_CASES = build_test_cases_init((releaser_init_paths,))


@pytest.mark.asyncio
@pytest.mark.parametrize("test_case", TEST_CASES, ids=lambda test_case: test_case.name)
async def test_releaser_init(
    dagger_session: dagger.Session, test_case: TestCaseInit
) -> None:
    """Test releaser init function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
        test_case: A test case.
    """
    actual, expected = await init_paths(Releaser, test_case)

    assert actual == expected


@pytest.mark.asyncio
async def test_releaser_dry_run(dagger_session: dagger.Session) -> None:
    """Test releaser dry run function module.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = await new_project(Releaser)

    output = await (await Releaser.create(ws=init_source.as_workspace())).dry_run(
        platform=PLATFORM_DEFAULT
    )

    assert "tag to create: v0.0.0" in output


@pytest.mark.asyncio
async def test_releaser_release_nothing_to_release(
    dagger_session: dagger.Session,
) -> None:
    """Test that release does nothing without commits to release.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = await run_commands(
        await new_project(Releaser),
        ORIGIN_COMMAND,
        ["git", "update-ref", "refs/remotes/origin/main", "HEAD"],
    )

    tag = await (await Releaser.create(ws=init_source.as_workspace())).release(
        core().set_secret("auth_token", "token"), platform=PLATFORM_DEFAULT
    )

    assert not tag


@pytest.mark.asyncio
async def test_releaser_release_missing_release(
    dagger_session: dagger.Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that release does nothing without commits to release.

    Args:
        dagger_session: The active Dagger engine session fixture.
        monkeypatch: Pytest monkeypatch fixture.
    """
    project = await run_commands(
        await new_project(Releaser), commit_command("feat: add thing"), ORIGIN_COMMAND
    )
    releaser = await Releaser.create(ws=project.as_workspace())
    container = await releaser._exec_container(releaser.source, [], PLATFORM_DEFAULT)
    bump_result = await Releaser._Releaser__bump(  # ty: ignore[missing-attribute]
        container, VCS_USER_NAME_DAGGER_DEFAULT, VCS_USER_EMAIL_DAGGER_DEFAULT
    )
    assert bump_result is not None
    released = await run_commands(
        bump_result[0].directory("."),
        ["git", "update-ref", "refs/remotes/origin/main", "HEAD"],
    )
    requests = []

    async def create_releases(*args: object) -> None:
        requests.append(args)

    monkeypatch.setattr(
        Releaser, "_Releaser__create_releases", staticmethod(create_releases)
    )

    tag = await (await Releaser.create(ws=released.as_workspace())).release(
        core().set_secret("auth_token", "token"), platform=PLATFORM_DEFAULT
    )

    assert not tag
    [(_, release_tag, notes, *_)] = requests
    assert release_tag == "v0.1.0"
    assert "add thing" in notes


@pytest.mark.asyncio
async def test_releaser_release_outside_branch(dagger_session: dagger.Session) -> None:
    """Test that release fails outside the top of the release branch.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = await run_commands(await new_project(Releaser), ORIGIN_COMMAND)
    releaser = await Releaser.create(ws=init_source.as_workspace())

    with pytest.raises(RuntimeError, match="Releases can only be made"):
        await releaser.release(
            core().set_secret("auth_token", "token"), platform=PLATFORM_DEFAULT
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("vcs_user_name", "vcs_user_email"),
    [
        (VCS_USER_NAME_DAGGER_DEFAULT, VCS_USER_EMAIL_DAGGER_DEFAULT),
        ("Release Bot", "release@example.com"),
    ],
    ids=["default_identity", "custom_identity"],
)
async def test_releaser_bump(
    dagger_session: dagger.Session, vcs_user_name: str, vcs_user_email: str
) -> None:
    """Test the version and the Git identities of the release commit.

    Args:
        dagger_session: The active Dagger engine session fixture.
        vcs_user_name: Release commit author and committer name.
        vcs_user_email: Release commit author and committer email.
    """
    init_source = await run_commands(
        await new_project(Releaser), commit_command("feat: add thing")
    )
    releaser = await Releaser.create(ws=init_source.as_workspace())
    container = await releaser._exec_container(releaser.source, [], PLATFORM_DEFAULT)
    bump_result = await Releaser._Releaser__bump(  # ty: ignore[missing-attribute]
        container, vcs_user_name, vcs_user_email
    )

    assert bump_result is not None
    bump_container, version = bump_result
    assert version == Version("0.1.0")
    identities = await bump_container.with_exec(
        ["git", "log", "-1", "--format=%an|%ae|%cn|%ce"]
    ).stdout()
    assert identities.strip() == "|".join((vcs_user_name, vcs_user_email) * 2)


@pytest.mark.parametrize(
    ("push_url", "endpoint", "authorization_header", "notes_key"),
    [
        (
            "https://github.com/owner/repo.git",
            "https://api.github.com/repos/owner/repo/releases",
            "Authorization: Bearer",
            "body",
        ),
        (
            "https://gitlab.com/group/repo.git",
            "https://gitlab.com/api/v4/projects/group%2Frepo/releases",
            "PRIVATE-TOKEN:",
            "description",
        ),
        (
            "https://git.example.org:8443/group/subgroup/repo",
            "https://git.example.org:8443/api/v4/projects/group%2Fsubgroup%2Frepo/releases",
            "PRIVATE-TOKEN:",
            "description",
        ),
    ],
    ids=["github", "gitlab", "gitlab_self_managed"],
)
def test_build_release_request(
    push_url: str, endpoint: str, authorization_header: str, notes_key: str
) -> None:
    """Test the release request built for each SCM.

    Args:
        push_url: Credential-free HTTPS push URL.
        endpoint: Expected API endpoint.
        authorization_header: Expected authorization header prefix.
        notes_key: Expected payload key holding the release notes.
    """
    notes = '### Added\n\n- add "quoted" thing'

    request = Releaser._build_release_request(push_url, "v0.1.0", notes)

    assert request[:2] == (endpoint, authorization_header)
    tag_path = "/tags/v0.1.0" if notes_key == "body" else "/v0.1.0"
    assert request[3] == endpoint + tag_path
    assert json.loads(request[2]) == {
        "tag_name": "v0.1.0",
        "name": "v0.1.0",
        notes_key: notes,
    }


@pytest.mark.asyncio
async def test_releaser_dry_run_failure(dagger_session: dagger.Session) -> None:
    """Test that a failing dry run is an error.

    Args:
        dagger_session: The active Dagger engine session fixture.
    """
    init_source = (await new_project(Releaser)).with_new_file(".cz.toml", "[broken\n")
    releaser = await Releaser.create(ws=init_source.as_workspace())

    with pytest.raises(RuntimeError):
        await releaser.dry_run(platform=PLATFORM_DEFAULT)


@pytest.mark.parametrize(
    ("remote_url", "push_url"),
    [
        ("git@github.com:owner/repo.git", "https://github.com/owner/repo.git"),
        ("ssh://git@host.com:2222/owner/repo.git", "https://host.com/owner/repo.git"),
        (
            "https://user:password@host.com:8443/owner/repo",
            "https://host.com:8443/owner/repo",
        ),
    ],
    ids=["scp", "ssh_port", "credentials"],
)
def test_releaser_normalize_to_https(remote_url: str, push_url: str) -> None:
    """Test the push URL built from a remote URL.

    Args:
        remote_url: Remote URL of the repository.
        push_url: Expected push URL.
    """
    normalize = Releaser._Releaser__normalize_to_https  # ty: ignore[missing-attribute]

    assert normalize(remote_url) == push_url
