#!/usr/bin/env python3
"""
Linear Issue Update Script — Scaffolding with working API examples.

Usage:
    python update_linear_issues.py

Examples included:
    1. List teams
    2. List projects
    3. List workflow states for a team
    4. Search issues by identifier (e.g. JAN-17)
    5. Update issue state (e.g. move to "In Progress")
    6. Add a comment to an issue
    7. Update issue title/description
    8. Bulk update issues by project
"""

import json
import os
import sys
import urllib.error
import urllib.request

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

LINEAR_API_URL = "https://api.linear.app/graphql"
LINEAR_API_KEY = os.environ.get("LINEAR_API_KEY", "").strip()

TEAM_NAME = "Jana"


# ---------------------------------------------------------------------------
# GraphQL helper (reused from import_linear_issues.py)
# ---------------------------------------------------------------------------

def gql(query, variables=None):
    payload = {"query": query, "variables": variables or {}}
    req = urllib.request.Request(
        LINEAR_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": LINEAR_API_KEY,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode() if e.fp else ""
        try:
            err_json = json.loads(body)
            msg = err_json.get("errors", err_json.get("message", body))
        except Exception:
            msg = body or str(e)
        print(f"  API HTTP {e.code}: {msg}")
        raise
    if "errors" in data:
        print("  GraphQL errors:", data["errors"])
        raise Exception(data["errors"])
    return data["data"]


# ---------------------------------------------------------------------------
# 1. List teams
# ---------------------------------------------------------------------------

def list_teams():
    print("\n=== Teams ===")
    data = gql("{ teams(first: 50) { nodes { id name key } } }")
    for t in data["teams"]["nodes"]:
        print(f"  {t['key']:6s}  {t['name']:30s}  id={t['id']}")
    return data["teams"]["nodes"]


# ---------------------------------------------------------------------------
# 2. List projects
# ---------------------------------------------------------------------------

def list_projects():
    print("\n=== Projects ===")
    data = gql("""
        { projects(first: 50) { nodes { id name state } } }
    """)
    for p in data["projects"]["nodes"]:
        print(f"  [{p['state']:8s}]  {p['name']:40s}  id={p['id']}")
    return data["projects"]["nodes"]


# ---------------------------------------------------------------------------
# 3. List workflow states for a team
# ---------------------------------------------------------------------------

def list_states(team_id):
    print("\n=== Workflow States ===")
    data = gql("""
        query($id: String!) {
            team(id: $id) { states { nodes { id name type position } } }
        }
    """, {"id": team_id})
    states = sorted(data["team"]["states"]["nodes"], key=lambda s: s["position"])
    for s in states:
        print(f"  {s['type']:12s}  {s['name']:20s}  id={s['id']}")
    return states


# ---------------------------------------------------------------------------
# 4. Search issues by identifier (e.g. JAN-17)
# ---------------------------------------------------------------------------

def find_issue(identifier):
    print(f"\n=== Find Issue: {identifier} ===")
    team_key, number = identifier.split("-", 1)
    data = gql("""
        query($filter: IssueFilter) {
            issues(filter: $filter, first: 5) {
                nodes { id identifier title state { name } project { name } }
            }
        }
    """, {"filter": {"team": {"key": {"eq": team_key}}, "number": {"eq": int(number)}}})
    issues = data["issues"]["nodes"]
    for i in issues:
        state = i.get("state", {}).get("name", "?")
        project = (i.get("project") or {}).get("name", "—")
        print(f"  {i['identifier']:8s}  [{state}]  {i['title']}")
        print(f"           project={project}  id={i['id']}")
    return issues


# ---------------------------------------------------------------------------
# 5. Update issue state (move to a different workflow state)
# ---------------------------------------------------------------------------

def update_issue_state(issue_id, state_id):
    print(f"\n=== Update Issue State ===")
    data = gql("""
        mutation($id: String!, $input: IssueUpdateInput!) {
            issueUpdate(id: $id, input: $input) {
                success
                issue { identifier title state { name } }
            }
        }
    """, {"id": issue_id, "input": {"stateId": state_id}})
    result = data["issueUpdate"]
    issue = result.get("issue", {})
    print(f"  success={result['success']}")
    print(f"  {issue.get('identifier')} — {issue.get('title')} → [{issue.get('state', {}).get('name')}]")
    return result


# ---------------------------------------------------------------------------
# 6. Add a comment to an issue
# ---------------------------------------------------------------------------

def add_comment(issue_id, body):
    print(f"\n=== Add Comment ===")
    data = gql("""
        mutation($input: CommentCreateInput!) {
            commentCreate(input: $input) {
                success
                comment { id body createdAt }
            }
        }
    """, {"input": {"issueId": issue_id, "body": body}})
    result = data["commentCreate"]
    print(f"  success={result['success']}")
    if result["success"]:
        c = result["comment"]
        print(f"  comment id={c['id']}  created={c['createdAt']}")
    return result


# ---------------------------------------------------------------------------
# 7. Update issue title and/or description
# ---------------------------------------------------------------------------

def update_issue(issue_id, title=None, description=None):
    print(f"\n=== Update Issue ===")
    input_data = {}
    if title:
        input_data["title"] = title
    if description:
        input_data["description"] = description
    if not input_data:
        print("  Nothing to update")
        return None

    data = gql("""
        mutation($id: String!, $input: IssueUpdateInput!) {
            issueUpdate(id: $id, input: $input) {
                success
                issue { identifier title description }
            }
        }
    """, {"id": issue_id, "input": input_data})
    result = data["issueUpdate"]
    issue = result.get("issue", {})
    print(f"  success={result['success']}")
    print(f"  {issue.get('identifier')} — {issue.get('title')}")
    return result


# ---------------------------------------------------------------------------
# 8. List issues in a project (useful for bulk operations)
# ---------------------------------------------------------------------------

def list_project_issues(project_name, limit=25):
    print(f"\n=== Issues in '{project_name}' ===")
    data = gql("""
        query($filter: IssueFilter) {
            issues(filter: $filter, first: 100) {
                nodes { id identifier title state { name } priority }
            }
        }
    """, {"filter": {"project": {"name": {"eq": project_name}}}})
    issues = data["issues"]["nodes"]
    for i in issues[:limit]:
        state = i.get("state", {}).get("name", "?")
        print(f"  {i['identifier']:8s}  [{state:15s}]  {i['title']}")
    if len(issues) > limit:
        print(f"  ... and {len(issues) - limit} more")
    return issues


# ---------------------------------------------------------------------------
# Main — run all examples (read-only by default, writes are commented out)
# ---------------------------------------------------------------------------

def main():
    if not LINEAR_API_KEY:
        print("Error: Set the LINEAR_API_KEY environment variable.", file=sys.stderr)
        sys.exit(1)

    print("Linear API — Update Script Scaffolding")
    print(f"API URL: {LINEAR_API_URL}")
    print(f"API Key: {LINEAR_API_KEY[:12]}...")

    # 1. List teams and find ours
    teams = list_teams()
    team = next((t for t in teams if t["name"] == TEAM_NAME), None)
    if not team:
        print(f"\n  Team '{TEAM_NAME}' not found")
        sys.exit(1)
    team_id = team["id"]

    # 2. List projects
    projects = list_projects()

    # 3. List workflow states
    states = list_states(team_id)

    # 4. Find a specific issue
    issues = find_issue("JAN-17")

    # 5. List issues in a project
    list_project_issues("User Authentication Workflow")

    # -----------------------------------------------------------------------
    # WRITE OPERATIONS — uncomment to run
    # -----------------------------------------------------------------------

    # Move JAN-17 to "In Progress":
    #   state_id = next(s["id"] for s in states if s["name"] == "In Progress")
    #   issue_id = issues[0]["id"]
    #   update_issue_state(issue_id, state_id)

    # Add a comment:
    #   add_comment(issues[0]["id"], "Starting work on this issue.")

    # Update title:
    #   update_issue(issues[0]["id"], title="New title here")

    print("\n=== Done ===")
    print("Uncomment write operations in main() to update issues.")


if __name__ == "__main__":
    main()
