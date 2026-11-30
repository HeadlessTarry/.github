#!/usr/bin/env bash
# Applies the HeadlessTarry org rulesets and the Actions SHA-pinning policy.
# Needs a gh token with the admin:org scope: gh auth refresh -h github.com -s admin:org
# See docs/org-settings.md.
set -euo pipefail

ORG="HeadlessTarry"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CHECKS_RULESET="$ROOT/org-settings/checks-ruleset.json"
REVIEW_RULESET="$ROOT/org-settings/review-ruleset.json"

activate_checks=false
dry_run=false

usage() {
	cat <<EOF
Usage: $(basename "$0") [--activate-checks] [--dry-run]

  --activate-checks  Set the checks ruleset to active. Without it, a new checks
                     ruleset is created disabled and an existing one keeps its
                     current enforcement.
  --dry-run          Print each write request instead of sending it.
EOF
}

while [[ $# -gt 0 ]]; do
	case "$1" in
	--activate-checks) activate_checks=true ;;
	--dry-run) dry_run=true ;;
	-h | --help)
		usage
		exit 0
		;;
	*)
		usage >&2
		exit 2
		;;
	esac
	shift
done

# send METHOD PATH: sends the JSON body on stdin, or prints it under --dry-run.
send() {
	if [[ "$dry_run" == true ]]; then
		echo "--- $1 $2"
		jq .
	else
		gh api -X "$1" "$2" --input - >/dev/null
		echo "$1 $2: done"
	fi
}

# upsert_ruleset FILE [ENFORCEMENT]: creates the org ruleset named in FILE, or
# updates the one with that name. ENFORCEMENT overrides the enforcement; when it
# is empty, an existing ruleset keeps its live enforcement.
upsert_ruleset() {
	local file="$1" enforcement="${2:-}" name id body
	name="$(jq -r .name "$file")"
	id="$(gh api --paginate "orgs/$ORG/rulesets" | jq -r --arg n "$name" '.[] | select(.name == $n) | .id')"

	if [[ -n "$id" ]]; then
		if [[ -z "$enforcement" ]]; then
			enforcement="$(gh api "orgs/$ORG/rulesets/$id" --jq .enforcement)"
		fi
		body="$(jq --arg e "$enforcement" '.enforcement = $e' "$file")"
		echo "Updating ruleset '$name' ($id), enforcement $enforcement"
		send PUT "orgs/$ORG/rulesets/$id" <<<"$body"
	else
		body="$(jq --arg e "$enforcement" 'if $e != "" then .enforcement = $e else . end' "$file")"
		echo "Creating ruleset '$name', enforcement $(jq -r .enforcement <<<"$body")"
		send POST "orgs/$ORG/rulesets" <<<"$body"
	fi
}

# require_sha_pinning: turns on sha_pinning_required and keeps the org's other
# Actions permissions, because the PUT requires enabled_repositories.
require_sha_pinning() {
	local body
	body="$(gh api "orgs/$ORG/actions/permissions" |
		jq '{enabled_repositories, allowed_actions, sha_pinning_required: true}
		    | with_entries(select(.value != null))')"
	echo "Requiring actions to be pinned to a full commit SHA"
	send PUT "orgs/$ORG/actions/permissions" <<<"$body"
}

upsert_ruleset "$REVIEW_RULESET" active
if [[ "$activate_checks" == true ]]; then
	upsert_ruleset "$CHECKS_RULESET" active
else
	upsert_ruleset "$CHECKS_RULESET"
fi
require_sha_pinning
