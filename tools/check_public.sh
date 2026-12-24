#!/bin/bash
# Fails if the files of git must not be public.
#   bash tools/check_public.sh [--untracked]     --untracked also checks new files that git does not ignore
# It checks: private paths, user names, email addresses, private folders, files over 50 MB, and audio that
# our code did not make. The user names come from this machine when the script runs. Add more words with
# RB_PRIVATE_WORDS="word word". A text check: it cannot find all private material.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
git rev-parse --git-dir >/dev/null 2>&1 || { echo "check_public: not a git repository" >&2; exit 1; }
more=()
[ "${1:-}" = --untracked ] && more=(--others --exclude-standard)
list() { git ls-files -z --cached "${more[@]}" | while IFS= read -r -d '' f; do if [ -f "$f" ] && [ "$f" != tools/check_public.sh ]; then printf '%s\0' "$f"; fi; done; }

bad=0
report() { echo "check_public: $1:"; echo "$2" | head -20 | sed 's/^/  /'; bad=1; }

# Paths of one machine. Also binary files: exporters can write the path of a source file into them.
paths='[A-Za-z]:[\\/]+(Users|BevyRattle)[\\/]|/mnt/[a-z]/[A-Za-z]|/(f|c)/BevyRattle|/root/|/home/[a-z][a-z0-9_-]+/|/Users/[A-Za-z]'
out=$(list | LC_ALL=C xargs -0 -r grep -HnaoE -- "$paths" 2>/dev/null)
[ -n "$out" ] && report "private paths" "$out"

words="${RB_PRIVATE_WORDS:-}"
words="$words ${USER:-} ${USERNAME:-} $(git config user.name 2>/dev/null) $(git config user.email 2>/dev/null)"
for w in $words; do
    case ${w,,} in root|runner|user|admin|ubuntu) continue ;; esac
    [ ${#w} -ge 4 ] || continue
    # No -F: the grep of Git Bash can crash with -i -F. The word is escaped for a regular expression.
    pattern=$(printf '%s' "$w" | sed 's/[][\\.*^$+?(){}|]/\\&/g')
    out=$(list | LC_ALL=C xargs -0 -r grep -HnIiwE -- "$pattern" 2>/dev/null)
    code=$?    # 0 or 123: xargs gives 123 when a grep found nothing
    [ "$code" -eq 0 ] || [ "$code" -eq 123 ] || report "the search for user names failed (exit $code)" "$w"
    [ -n "$out" ] && report "a user name of this machine" "$out"
done

out=$(list | xargs -0 -r grep -HnIoE '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}' 2>/dev/null |
    grep -vE ':(noreply@anthropic\.com|git@github\.com)$|@example\.(com|org)$')
[ -n "$out" ] && report "email addresses" "$out"

out=$(git ls-files "${more[@]}" --cached | grep -E '(^|/)(assets_private|docs_private)(/|$)')
[ -n "$out" ] && report "private folders" "$out"

out=$(list | xargs -0 -r stat -c '%s %n' | awk '$1 > 50 * 1024 * 1024')
[ -n "$out" ] && report "files over 50 MB" "$out"

# A sound file is allowed only if tools/audio_made_here.txt names it (one line: FILE SCRIPT) and the script
# that made it is in git.
out=$(list | tr '\0' '\n' | grep -iE '\.(wav|ogg|mp3|flac|opus|aif|aiff|m4a)$' | while IFS= read -r f; do
    script=$(awk -v f="$f" '$1 == f { print $2 }' tools/audio_made_here.txt 2>/dev/null)
    [ -n "$script" ] && git ls-files --error-unmatch "$script" >/dev/null 2>&1 || echo "$f"
done)
[ -n "$out" ] && report "audio that our code did not make" "$out"

[ "$bad" -eq 0 ] && echo "check_public: ok"
exit "$bad"
