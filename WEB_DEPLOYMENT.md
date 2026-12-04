# GitHub Pages deployment

The repository includes a GitHub Actions workflow that builds and publishes the game:

1. Create a GitHub repository and push the project files to it.
2. In the repository, open **Settings > Pages** and set the publishing source to **GitHub Actions**.
3. Push a commit. The workflow builds the browser version and deploys it; the site URL appears in the workflow run's deployment environment.

To build locally instead, install `requirements-web.txt` and run `python build_web.py`. The static site is in `web_app/build/web`; the generated `web_app/build/web.zip` is suitable for itch.io's HTML5 upload.

Profiles and the Infinity leaderboard are stored in that browser's local storage. They are not shared between visitors or devices; profiles in the same browser can still compare scores. Clearing the browser's site data will remove those profiles.

The browser version runs as a single-player game. A shared online scoreboard or simultaneous multiplayer is not included.
