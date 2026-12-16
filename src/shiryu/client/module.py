"""module module."""

from enum import Enum, auto, unique
from pathlib import Path, PurePosixPath
from typing import final

from dagger_clients.core import Container, Directory
from packaging.version import Version

from ..base.context import SDKModuleInitContextContainer
from ..base.module import (
    PlatformType,
    ProjectMetadata,
    ProjectNameType,
    SCMType,
    SDKModule,
    SDKModuleInitializer,
)
from ..base.utils.dagger.directory import directory_with_new_file
from ..base.utils.dagger.file import TargetFile
from ..base.utils.dagger.function import SourceType
from ..base.utils.dagger.metadata import DaggerModuleMetadata
from ..base.utils.template import Template, TemplateFile
from .context import SDKClientModuleInitContextDirectory
from .templates import PYTHON_JINJA_ENVIRONMENT
from .utils.dagger.client import container_uv
from .utils.path import SOURCE_CODE_FOLDER, SOURCE_CODE_PATH
from .utils.python import get_package_name_canonical
from .utils.toml.common import merge_toml
from .utils.toml.pyproject import PyProjectToml
from .utils.toml.uv import UvToml


@unique
class ExecutionMode(Enum):
    """Execution mode options."""

    SCRIPT = auto()
    MODULE = auto()


class SDKClientModuleInitializer(
    SDKModuleInitializer[SDKClientModuleInitContextDirectory]
):
    """Python specific implementation of SDKModuleInitializer."""

    @final
    @staticmethod
    def _create_init_context_directory() -> SDKClientModuleInitContextDirectory:
        """Create an initialization context directory.

        Returns:
            An initialization context directory.
        """
        return SDKClientModuleInitContextDirectory()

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
        init_context_directory.source_code_files_folders.add(SOURCE_CODE_FOLDER)
        init_context_directory.vcs.exclude_files_folders.update(
            {"*.py[cod]", "/.venv/", "__pycache__/"}
        )
        return init_context_directory

    @final
    @staticmethod
    def _pyproject_toml_template_file() -> TemplateFile:
        """Get the pyproject.toml template file.

        Returns:
            The pyproject.toml template file.
        """
        return TemplateFile(Path("pyproject.toml"))

    @final
    @staticmethod
    def _uv_lower_bound_requires_python() -> Version:
        """Uv lower bound requires python.

        Returns:
            Uv lower bound requires python.
        """
        # - uv minium python support - https://docs.astral.sh/uv/reference/policies/python/#python-versions
        return Version("3.6")

    @final
    @staticmethod
    def _uv_toml_template_file() -> TemplateFile:
        """uv.toml template file.

        Returns:
            The uv.toml template file.
        """
        return TemplateFile(Path("uv.toml"))

    @final
    @classmethod
    def _uv_cmd(cls) -> list[str]:
        """Build the base `uv` command pre-configured with the config file.

        Returns:
            Command argument list starting with `uv` and `--config-file` pointing to the
            resolved `uv.toml` path.
        """
        return ["uv", f"--config-file={cls._uv_toml_template_file().output_path}"]

    @classmethod
    async def _init_directory(  # noqa: PLR0913, PLR0917
        cls,
        init_directory: Directory,
        init_context_directory: SDKClientModuleInitContextDirectory,
        project_metadata: ProjectMetadata,
        scm: SCMType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
        source: SourceType,
    ) -> Directory:
        """Build the initialization directory.

        Args:
            init_directory: The dagger directory to initialize.
            init_context_directory: SDK module initialization directory context.
            project_metadata: Project metadata.
            scm: Project Source Code Management (SCM) list to be targeted or configured.
            platform: The container platform used for initialization.
            container_security_audit_file: Container security audit file.
            source: The input project directory.

        Returns:
            The initialization directory.
        """
        init_directory = await super()._init_directory(
            init_directory,
            init_context_directory,
            project_metadata,
            scm,
            platform,
            container_security_audit_file,
            source,
        )
        project_name = project_metadata.name
        package_name_canonical = get_package_name_canonical(project_name)
        # A decision is made to not run uv init and let shiryu create the files.
        pyproject_toml_template_file = cls._pyproject_toml_template_file()
        # pyproject.toml
        dependency_groups = init_context_directory.dependency_groups
        lower_bound_requires_python = max(
            cls._uv_lower_bound_requires_python(),
            dependency_groups.lower_bound_requires_python,
        )
        pyproject_toml_path = str(pyproject_toml_template_file.output_path)
        pyproject_toml = PyProjectToml.build(
            project_metadata,
            cls._readme_md_template_file(),
            cls._license_template_file(),
            lower_bound_requires_python,
            dependency_groups,
        )
        if await source.exists(pyproject_toml_path):
            existing_pyproject = PyProjectToml.from_string(
                await source.file(pyproject_toml_path).contents()
            )
            existing_pyproject.merge(pyproject_toml)
            pyproject_toml = existing_pyproject
        init_directory = init_directory.with_new_file(
            pyproject_toml_path,
            pyproject_toml.to_string(),
        )
        source_code_package_name_canonical_path = (
            SOURCE_CODE_PATH / package_name_canonical
        )
        # uv.toml
        uv_toml_template_file = cls._uv_toml_template_file()
        uv_toml_path = str(uv_toml_template_file.output_path)
        uv_toml = UvToml.build()
        if await source.exists(uv_toml_path):
            existing_uv_toml = UvToml.from_string(
                await source.file(uv_toml_path).contents()
            )
            existing_uv_toml.merge(uv_toml)
            uv_toml = existing_uv_toml
        init_directory = init_directory.with_new_file(uv_toml_path, uv_toml.to_string())
        # uv.lock
        # uv run needs the project to be a package and have files.
        # <source_code>/<package_name>/__init__.py
        __init___py_template_mapping = {"package_name": project_name}
        __init___py_template = Template(
            PYTHON_JINJA_ENVIRONMENT,
            TemplateFile(
                Path("__init__.py"),
                output_directory=source_code_package_name_canonical_path,
            ),
            __init___py_template_mapping,
        )
        init_directory = directory_with_new_file(init_directory, __init___py_template)
        lock_directory = (
            (
                await container_uv(
                    platform,
                    container_security_audit_file,
                    TargetFile(
                        file=init_directory.file(uv_toml_path),
                        output_path=uv_toml_template_file.output_path,
                    ),
                )
            )
            .with_directory(".", source.with_directory(".", init_directory))
            .with_exec([*cls._uv_cmd(), "lock"])
            .directory(".")
        )
        return init_directory.with_file("uv.lock", lock_directory.file("uv.lock"))


type SDKClientModuleInitializerType = type[SDKClientModuleInitializer]


class SDKClientModule(
    SDKModule[SDKClientModuleInitializerType, SDKModuleInitContextContainer]
):
    """Python specific implementation of SDKModule."""

    @staticmethod
    def _initializer_cls() -> SDKClientModuleInitializerType:
        """Initializer class.

        Returns:
            The initializer class.
        """
        return SDKClientModuleInitializer

    @classmethod
    def _generated_files_merged_on_init(cls) -> frozenset[PurePosixPath]:
        """Return generated configuration and lock files retained during init."""
        return frozenset(
            {
                PurePosixPath(path)
                for path in (
                    "pyproject.toml",
                    "uv.toml",
                    "uv.lock",
                    "ruff.toml",
                    "ty.toml",
                    "cchk.toml",
                    ".pymarkdown.toml",
                    ".cz.toml",
                    "zensical.toml",
                )
            }
        )

    @classmethod
    async def _merge_generated_files(
        cls, init_directory: Directory, source: SourceType
    ) -> Directory:
        """Merge existing TOML files after all module templates are generated.

        Args:
            init_directory: Generated project directory.
            source: Existing project directory.

        Returns:
            Generated directory with existing TOML settings preserved.
        """
        already_merged = {
            PurePosixPath("pyproject.toml"),
            PurePosixPath("uv.toml"),
            PurePosixPath("uv.lock"),
            PurePosixPath("cchk.toml"),
            PurePosixPath("ruff.toml"),
            PurePosixPath(".pymarkdown.toml"),
            PurePosixPath("zensical.toml"),
        }
        toml_files = cls._generated_files_merged_on_init() - already_merged
        for path in sorted(toml_files):
            path_str = str(path)
            if await source.exists(path_str) and await init_directory.exists(path_str):
                try:
                    contents = merge_toml(
                        await source.file(path_str).contents(),
                        await init_directory.file(path_str).contents(),
                    )
                except ValueError as exc:
                    msg = f"Cannot merge {path_str}: {exc}"
                    raise ValueError(msg) from exc
                init_directory = init_directory.with_new_file(path_str, contents)
        return init_directory

    @final
    @classmethod
    async def _get_project_metadata(
        cls,
        source: SourceType,
        project_name: ProjectNameType,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
    ) -> ProjectMetadata:
        """Get project metadata.

        Args:
            source: Project source directory.
            project_name: Project name.
            platform: The container platform.
            container_security_audit_file: Container security audit file.

        Returns:
            The project metadata.
        """
        initializer = cls._initializer_cls()
        project_metadata = await super()._get_project_metadata(
            source, project_name, platform, container_security_audit_file
        )
        pyproject_toml_path_str = str(
            initializer._pyproject_toml_template_file().output_path
        )
        if await source.exists(pyproject_toml_path_str):
            pyproject_toml = PyProjectToml.from_string(
                await source.file(pyproject_toml_path_str).contents()
            )
            return pyproject_toml.project_metadata(project_metadata)
        return project_metadata

    @final
    @staticmethod
    def _create_init_context_container() -> SDKModuleInitContextContainer:
        """Create an initialization context container.

        Returns:
            An initialization context container.
        """
        return SDKModuleInitContextContainer()

    @final
    @classmethod
    async def _dependencies_security_audit_file(cls, source: SourceType) -> TargetFile:
        """Get the project dependencies security audit file.

        Args:
            source: Project source directory.

        Returns:
            The project dependencies security audit file.
        """
        initializer_cls = cls._initializer_cls()
        uv_toml_output_path = initializer_cls._uv_toml_template_file().output_path
        uv_toml_output_path_str = str(uv_toml_output_path)

        return TargetFile(source.file(uv_toml_output_path_str), uv_toml_output_path)

    @final
    @staticmethod
    async def _base_container(
        init_context_container: SDKModuleInitContextContainer,
        platform: PlatformType,
        container_security_audit_file: TargetFile,
        dependencies_security_audit_file: TargetFile | None,
    ) -> Container:
        """Base container.

        Args:
            init_context_container: SDK module initialization container context.
            platform: The container platform.
            container_security_audit_file: Container security audit file.
            dependencies_security_audit_file: Project dependencies security audit file.

        Returns:
            A base container.
        """
        if dependencies_security_audit_file is None:
            msg = "Project dependencies security audit file not found."
            raise FileNotFoundError(msg)
        return await container_uv(
            platform,
            container_security_audit_file,
            dependencies_security_audit_file,
            apt_packages=frozenset(init_context_container.container_packages),
        )

    @final
    @classmethod
    def _build_uv_run_command(
        cls, command: list[str], *, execution_mode: ExecutionMode = ExecutionMode.MODULE
    ) -> list[str]:
        """Builds the uv run command.

        Args:
            command: A command as a list of strings.
            execution_mode: The execution mode to launch the target.

        Returns:
            The uv command to run.
        """
        initializer = cls._initializer_cls()
        return [
            *initializer._uv_cmd(),
            "run",
            "--locked",
            f"--group={cls.name()}",
            *(("--module",) if execution_mode is ExecutionMode.MODULE else ()),
            *command,
        ]
