from dynaconf import Dynaconf

settings = Dynaconf(
    envvar_prefix=False,
    environments=True,
    load_dotenv=True,
    settings_files=["settings.yml"],
)
