#!/usr/bin/env -S uv run --script
# /// script
# requires_python = ">=3.12"
# dependencies = [
#   "python-dotenv==1.1.1",
#   "requests==2.32.5"
# ]
# ///

# <xbar.title>GitHub Action Runs</xbar.title>
# <xbar.version>v1.0</xbar.version>
# <xbar.author>Hollie Steinman</xbar.author>
# <xbar.descption>Displays recent workflow runs in the toolbar.</xbar.descption>
# <xbar.dependencies>python</xbar.dependencies>
# <swiftbar.hideAbout>true</swiftbar.hideAbout>
# <swiftbar.hideRunInTerminal>true</swiftbar.hideRunInTerminal>
# <swiftbar.hideSwiftBar>true</swiftbar.hideSwiftBar>
# <swiftbar.hideDisablePlugin>true</swiftbar.hideDisablePlugin>


import base64
import json
import os
from datetime import datetime, timedelta, timezone

import requests
from dotenv import load_dotenv

# Timeframes
DROPDOWN_TIMEFRAME = timedelta(days=1)  # Include runs in the last
TOOLBAR_TIMEFRAME = timedelta(hours=1)  # Show the last run in the toolbar

# API consts
GITHUB_API_URI = 'https://api.github.com'
GITHUB_API_VERSION = '2022-11-28'

# Colors
COLOR_SUCCESS = '#3FB950'
COLOR_WARN = '#DBAB0A'
COLOR_ERROR = '#F85149'
COLOR_MUTED = '#9198A1'

# Completion Statuses
# These are only the statuses which have current support
STATUS_SUCCESS = 'success'
STATUS_FAILURE = 'failure'
STATUS_CANCELLED = 'cancelled'
STATUS_INCOMPLETE = None
COMPLETION_STATUSES = [STATUS_SUCCESS, STATUS_FAILURE, STATUS_CANCELLED, STATUS_INCOMPLETE]

# Max lengths
TOOLBAR_LENGTH = 45
DROPDOWN_LENGTH = 75


# ----------- Utils -----------
def snake_to_camel_case(s) -> str:
    pascal_case = ''.join(
        part.capitalize()
        for part
        in s.lower().split('_')
    )

    return pascal_case[0].lower() + pascal_case[1:]


def construct_sf_config(
    *,
    colors: list[str],
    rendering_mode: str = 'Palette',
    scale: str = 'medium',
    weight: str = 'medium',
    **kwargs,
) -> str:
    sf_config = {
        'renderingMode': rendering_mode,
        'colors': colors,
        'scale': scale,
        'weight': weight,
    }

    for (key, val) in kwargs.items():
        camel_case_key = snake_to_camel_case(key)
        sf_config[camel_case_key] = val

    # Convert config to base64 string
    config_str = json.dumps(sf_config)
    config_bytes = config_str.encode('utf-8')
    b64_bytes = base64.b64encode(config_bytes)
    return b64_bytes.decode('utf-8')


def github_request(url: str, **kwargs) -> requests.Response:
    access_token = os.getenv('GITHUB_ACCESS_TOKEN')

    response = requests.get(
        url,
        headers={
            'Authorization': f'Bearer {access_token}',
            'X-GitHub-Api-Version': GITHUB_API_VERSION,
        },
        **kwargs,
    )
    return response


def get_last_run(workflow_runs: list[dict]) -> dict | None:
    last_run = next(
        (
            run
            for run in workflow_runs
            if run['conclusion'] != STATUS_CANCELLED
        ),
        None
    )
    if last_run:
        # Check the last workflow's run time
        last_run_updated_at = datetime.strptime(last_run['updated_at'], '%Y-%m-%dT%H:%M:%SZ')
        last_run_updated_at = last_run_updated_at.replace(tzinfo=timezone.utc)

        utc_now = datetime.now(timezone.utc)
        toolbar_after = utc_now - TOOLBAR_TIMEFRAME
        if last_run_updated_at >= toolbar_after:
            return last_run

    return None


def determine_job_completion(job_url: str) -> float | None:
    response = github_request(url=job_url)

    # Non-critical, no need to error
    if response.status_code != 200:
        return None

    jobs = response.json()['jobs']
    num_jobs = len(jobs)
    if num_jobs == 0:
        return None

    completed_jobs = [
        job
        for job in jobs
        if job['conclusion'] == 'success'
    ]

    percent_complete = max(0, min(1, len(completed_jobs) / num_jobs))
    return round(percent_complete, 1)


def get_pr_url(number: int) -> str:
    repo = os.getenv('GITHUB_REPO')

    response = github_request(f'{GITHUB_API_URI}/repos/{repo}/pulls/{number}')
    if response.status_code == 200:
        return response.json()['html_url']

    # Fallback to manually constructed URL
    return f'https://github.com/{repo}/pull/{number}'


# ----------- Rendering -----------
def display_status(
    num_success: int = 0,
    num_in_progress: int = 0,
    num_failed: int = 0,
) -> None:
    print(
        f':checkmark.circle: {num_success} :circle.circle: {num_in_progress} :xmark.circle: {num_failed}'
        f'| sfcolor1={COLOR_SUCCESS} sfcolor2={COLOR_WARN} sfcolor3={COLOR_ERROR} '
        'trim=false'
    )


def display_run(workflow_run: dict, as_main_toolbar: bool = False) -> None:
    run_title = workflow_run['display_title']

    conclusion_status = workflow_run['conclusion']
    if conclusion_status == STATUS_SUCCESS:
        sf_config = construct_sf_config(colors=[COLOR_SUCCESS])
        title = f'{run_title}| sfimage=checkmark.circle sfconfig={sf_config}'
    elif conclusion_status == STATUS_FAILURE:
        sf_config = construct_sf_config(colors=[COLOR_ERROR])
        title = f'{run_title}| sfimage=xmark.circle sfconfig={sf_config}'
    elif conclusion_status == STATUS_CANCELLED:
        sf_config = construct_sf_config(colors=[COLOR_MUTED])
        title = f'{run_title}| sfimage=exclamationmark.octagon sfconfig={sf_config}'
    elif conclusion_status == STATUS_INCOMPLETE:
        # NOTE: variableValue config has not yet been released
        # jobs_url = workflow_run['jobs_url']
        # percent_complete = determine_job_completion(jobs_url)
        # sf_config = construct_sf_config(colors=[WARN_COLOR], variable_value=percent_complete)

        sf_config = construct_sf_config(colors=[COLOR_WARN])
        title = f'{run_title}| sfimage=circle.circle sfconfig={sf_config}'
    else:
        # Unsupported status
        return

    if as_main_toolbar:
        print(f' {title} trim=false length={TOOLBAR_LENGTH}')
        print('---')

        print(f"{workflow_run['head_branch']}|length={DROPDOWN_LENGTH}")
        print(f"Open...| href={workflow_run['html_url']}")

        pull_requests = workflow_run['pull_requests']
        if len(pull_requests) == 1:
            pull_request_url = get_pr_url(pull_requests[0]['number'])
            print(f'Open PR...| href={pull_request_url}')

        print('---')
    else:
        print(f"{title} href={workflow_run['html_url']} length={DROPDOWN_LENGTH}")


def display_toolbar(workflow_runs: list[dict]) -> None:
    if len(workflow_runs) == 0:
        display_status()
        return

    sorted_runs = sorted(workflow_runs, key=lambda r: r['updated_at'], reverse=True)

    # If there is a run within TOOLBAR_TIMEFRAME, show it in the toolbar
    last_run = get_last_run(sorted_runs)
    if last_run:
        display_run(last_run, as_main_toolbar=True)

    # Show a summary of all runs
    success_runs = []
    in_progress_runs = []
    failed_runs = []
    for run in sorted_runs:
        conclusion_status = run['conclusion']
        if conclusion_status == STATUS_SUCCESS:
            success_runs.append(run)
        elif conclusion_status == STATUS_FAILURE:
            failed_runs.append(run)
        elif conclusion_status == STATUS_INCOMPLETE:
            in_progress_runs.append(run)

    display_status(
        num_success=len(success_runs),
        num_in_progress=len(in_progress_runs),
        num_failed=len(failed_runs),
    )
    if not last_run:
        print('---')

    # Show a list of all runs
    for run in sorted_runs:
        if not last_run or run['id'] != last_run['id']:
            display_run(run)


# ----------- Main Functions -----------
def refresh_actions() -> None:
    repo = os.getenv('GITHUB_REPO')
    user = os.getenv('GITHUB_USER')

    utc_now = datetime.now(timezone.utc)
    actions_after = utc_now - DROPDOWN_TIMEFRAME

    response = github_request(
        url=f'{GITHUB_API_URI}/repos/{repo}/actions/runs',
        params={
            'actor': user,
            'created': f'>={actions_after.isoformat()}'
        }
    )

    if not response.status_code == 200:
        sf_config = construct_sf_config(colors=[COLOR_ERROR])
        print(f'API Error: {response.status_code}| sfimage=xmark.app.fill sfconfig={sf_config}')
        print('---')
        print('Retry| refresh=True')
        return

    # Filter runs by workflow ID — there are no API filters for this
    # NOTE: API pagination inherently limits a max of 30 runs
    workflow_id = os.getenv('GITHUB_WORKFLOW_ID')
    workflow_runs = response.json()['workflow_runs']
    filtered_runs = [
        run
        for run in workflow_runs
        if (
            (
                not workflow_id
                or run['workflow_id'] == int(workflow_id)
            )
            and run['conclusion'] in COMPLETION_STATUSES
        )
    ]

    display_toolbar(filtered_runs)


if __name__ == "__main__":
    load_dotenv()
    refresh_actions()
