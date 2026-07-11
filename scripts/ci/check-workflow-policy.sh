#!/bin/sh
set -eu

workflow_dir=.forgejo/workflows
workflow_files=$(find "$workflow_dir" -type f \( -name '*.yml' -o -name '*.yaml' \) -print)
[ -n "$workflow_files" ]

if grep -R -n -E \
  'docker:dind|--privileged|tcp://[^[:space:]]*:2375|/var/run/docker\.sock|/run/podman/podman\.sock|docker/setup-buildx-action|docker/build-push-action|docker/login-action|pull_request_target' \
  "$workflow_dir"; then
  echo "workflow contains a prohibited CI capability" >&2
  exit 1
fi

for reference in $(sed -n -E 's/^[[:space:]-]*uses:[[:space:]]*["'"'"']?([^"'"'"'[:space:]]+)["'"'"']?.*/\1/p' $workflow_files); do
  case "$reference" in
    ./*) continue ;;
    docker://*@sha256:*) revision=${reference##*@sha256:} ;;
    *@*) revision=${reference##*@} ;;
    *) revision= ;;
  esac
  case "$revision" in
    *[!0-9a-f]*) revision= ;;
  esac
  case "$reference" in
    docker://*) expected_length=64 ;;
    *) expected_length=40 ;;
  esac
  if [ "${#revision}" -ne "$expected_length" ]; then
    echo "action is not pinned to a full commit SHA or image digest: $reference" >&2
    exit 1
  fi
done

for image in $(sed -n -E 's/^[[:space:]]*image:[[:space:]]*["'"'"']?([^"'"'"'[:space:]]+)["'"'"']?.*/\1/p' $workflow_files); do
  digest=${image##*@sha256:}
  case "$digest" in
    *[!0-9a-f]*) digest= ;;
  esac
  if [ "$digest" = "$image" ] || [ "${#digest}" -ne 64 ]; then
    echo "workflow image is not pinned to a sha256 digest: $image" >&2
    exit 1
  fi
done

awk '
  function indentation(line, copy) {
    copy = line
    sub(/[^ ].*$/, "", copy)
    return length(copy)
  }

  FNR == 1 { job_env_indent = -1 }

  /^[ ]{0,4}env:[ ]*$/ {
    job_env_indent = indentation($0)
    next
  }

  /^[ ]{0,4}env:.*secrets\./ {
    print FILENAME ":" FNR ": job-level environment contains a secret" > "/dev/stderr"
    failed = 1
  }

  job_env_indent >= 0 && /^[ ]*[^ ]/ {
    current = indentation($0)
    if (current <= job_env_indent) {
      job_env_indent = -1
    } else if ($0 ~ /secrets\./) {
      print FILENAME ":" FNR ": job-level environment contains a secret" > "/dev/stderr"
      failed = 1
    }
  }

  END { exit failed }
' $workflow_files
