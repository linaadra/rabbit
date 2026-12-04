from pathlib import Path
import shutil
import subprocess
import sys


PROJECT_DIRECTORY = Path(__file__).resolve().parent
WEB_APP_DIRECTORY = PROJECT_DIRECTORY / "web_app"
RUNTIME_FILES = (
    "PythonApplication1.py",
    "angry.png",
    "angry (1).png",
    "background.wav",
    "carrot.png",
    "den_bck.png.jpeg",
    "explosion.wav",
    "laser.wav",
    "stone.png",
)


def main():
    WEB_APP_DIRECTORY.mkdir(exist_ok=True)
    for filename in RUNTIME_FILES:
        source = PROJECT_DIRECTORY / filename
        if not source.is_file():
            raise FileNotFoundError(f"Required game file is missing: {source}")
        destination_name = "main.py" if filename == "PythonApplication1.py" else filename
        shutil.copy2(source, WEB_APP_DIRECTORY / destination_name)

    shutil.copy2(PROJECT_DIRECTORY / "angry.png", WEB_APP_DIRECTORY / "favicon.png")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pygbag",
            "--build",
            "--archive",
            "--no_opt",
            "--disable-sound-format-error",
            "--title",
            "Fox vs Rabbits",
            str(WEB_APP_DIRECTORY),
        ],
        check=True,
    )
    print(f"Web build output: {WEB_APP_DIRECTORY / 'build' / 'web'}")


if __name__ == "__main__":
    main()
