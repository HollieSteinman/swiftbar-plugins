A personal collection of [SwiftBar](https://github.com/swiftbar/SwiftBar) plugins.

# Github Action Runs
![Example image](assets/github_action_runs.png)

This is a small script I put together to easily see an overview of my GitHub Action runs. The most recent run will display in the toolbar, and all other recent runs are displayed in a dropdown.

Requires `Python>=3.12` & `uv`.

## Config
Configuration is handled via environment vars, or a `.env` file.

```.env
GITHUB_ACCESS_TOKEN=    # A GitHub access token
GITHUB_REPO=            # The name of the repo to list runs for ("org/repo")
GITHUB_USER=            # Include only runs triggered by this GitHub user
GITHUB_WORKFLOW_ID=     # Include runs only for this workflow ID
```

The script may also be edited to adjust:
- `DROPDOWN_TIMEFRAME`: Determines the timeframe to list runs for.
- `TOOLBAR_TIMEFRAME` Determines the timeframe for the last run to be shown in the toolbar.
