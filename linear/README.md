# Linear API Utilities

Scripts for interacting with the [Linear](https://linear.app) GraphQL API to manage issues, projects, and workflow states for the Jana team.

## Scripts

| Script | Description |
|--------|-------------|
| `update_linear_issues.py` | Query and update Linear issues — list teams, projects, states, find/update issues, add comments |

## Setup

```bash
pip install -r requirements.txt
```

No external dependencies required — uses Python stdlib only (`urllib`, `json`). The `requirements.txt` is included for future extensions.

## Usage

```bash
python update_linear_issues.py
```

By default, only **read operations** run (list teams, projects, states, find issue, list project issues). Write operations are commented out in `main()`.

### Write Examples

Uncomment in `main()` to use:

```python
# Move JAN-17 to "In Progress"
state_id = next(s["id"] for s in states if s["name"] == "In Progress")
issue_id = issues[0]["id"]
update_issue_state(issue_id, state_id)

# Add a comment
add_comment(issues[0]["id"], "Starting work on this issue.")

# Update title
update_issue(issues[0]["id"], title="New title here")
```

## API Reference

| Function | Description |
|----------|-------------|
| `list_teams()` | List all teams |
| `list_projects()` | List all projects with status |
| `list_states(team_id)` | List workflow states (Backlog, Todo, In Progress, Done, etc.) |
| `find_issue("JAN-17")` | Look up a specific issue by identifier |
| `update_issue_state(issue_id, state_id)` | Move an issue to a different workflow state |
| `add_comment(issue_id, body)` | Add a comment to an issue |
| `update_issue(issue_id, title, description)` | Update issue title and/or description |
| `list_project_issues(project_name)` | List all issues in a project |

## Configuration

Set your API key in the environment (the script does not read keys from the repo):

```bash
export LINEAR_API_KEY="lin_api_..."
```

`LINEAR_API_URL` remains the default Linear GraphQL endpoint unless you change it in `update_linear_issues.py`.

## Team / Project Context

- **Team:** Jana (`JAN`)
- **Projects:** User Authentication Workflow, AWS Infrastructure Deployment, Async API Jobs Handling, User Onboarding Workflow, Historical Ingestion System
