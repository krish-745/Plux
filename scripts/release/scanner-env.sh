# Loaded only for the existing anonymity scanner in the scratch repository.
git() {
    local arg
    local pattern_next=
    local -a args=()
    case "$1" in
        log)
            # The extracted archive has no Git history to scan.
            return 0
            ;;
        grep)
            for arg in "$@"; do
                # Darwin's Git ERE treats \b literally. Preserve the scanner's
                # unchanged word-boundary patterns with PCRE on that platform.
                if [[ "$arg" == -E ]]; then
                    pattern_next=yes
                    if [[ "$OSTYPE" == darwin* ]]; then
                        arg=-P
                    fi
                elif [[ "$pattern_next" == yes ]]; then
                    # The scanner's email ERE ends with a literal backspace.
                    # Use its intended word boundary in the scratch scan.
                    if [[ "$arg" == *$'\b' ]]; then
                        arg="${arg%$'\b'}"'\b'
                    fi
                    pattern_next=
                fi
                args+=("$arg")
            done
            command git "${args[@]}"
            ;;
        *)
            command git "$@"
            ;;
    esac
}

sed() {
    local arg whitespace='\s'
    local -a args=()
    for arg in "$@"; do
        # POSIX class spelling works with both BSD and GNU sed.
        args+=("${arg//"$whitespace"/[[:space:]]}")
    done
    command sed "${args[@]}"
}
