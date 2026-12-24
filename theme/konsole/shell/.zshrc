# The Raye Shade terminal. rift-terminal-shell starts zsh on this file, so an
# account needs no file of its own; ~/.zshrc, when there is one, comes last
# and has the final word.
unset ZDOTDIR
_shade_new=$RIFT_NEW_TAB; unset RIFT_NEW_TAB
[[ -r ~/.zshenv ]] && source ~/.zshenv

HISTFILE=~/.zsh_history HISTSIZE=20000 SAVEHIST=20000
setopt hist_ignore_all_dups hist_ignore_space share_history auto_cd interactive_comments prompt_subst no_beep
bindkey -e
bindkey '^[[A' history-beginning-search-backward '^[[B' history-beginning-search-forward
bindkey '^[[H' beginning-of-line '^[[F' end-of-line '^[[3~' delete-char '^[[1;5C' forward-word '^[[1;5D' backward-word
WORDCHARS=${WORDCHARS//\//}

[[ -d ~/.cache ]] || mkdir -p ~/.cache
autoload -Uz compinit vcs_info add-zsh-hook && compinit -i -d ~/.cache/zcompdump-raye
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Z}'
eval "$(dircolors -b)"
zstyle ':completion:*' list-colors ${(s.:.)LS_COLORS}
alias ls='ls --color=auto' ll='ls -lh --color=auto' la='ls -lAh --color=auto' grep='grep --color=auto' ip='ip -color=auto'

# ---- prompt: who and where, then what matters in a test: git, VPN, failures
zstyle ':vcs_info:git:*' formats ' %F{4}(%b)%f'
zstyle ':vcs_info:git:*' actionformats ' %F{4}(%b, %a)%f'
zstyle ':vcs_info:*' enable git
_shade_vpn() {
    # tun0 and wg0 are VPNs; the address is the one a lab machine calls back
    reply=(${(f)"$(command ip -4 -o addr show up 2>/dev/null | awk '$2 ~ /^(tun|tap|wg|ppp|proton|nordlynx)/ {split($4,a,"/"); print $2" "a[1]}')"})
}
_shade_start() { _shade_t0=$EPOCHSECONDS }
_shade_prompt() {
    local code=$? took=$(( EPOCHSECONDS - ${_shade_t0:-$EPOCHSECONDS} )); unset _shade_t0
    vcs_info
    _shade_vpn
    _shade_right=
    (( code )) && _shade_right+="%F{1}✗ $code%f "
    (( took > 4 )) && _shade_right+="%F{5}${took}s%f "
    (( $#reply )) && _shade_right+="%F{2}VPN ${reply[1]#* }%f"
}
zmodload zsh/datetime
add-zsh-hook preexec _shade_start
add-zsh-hook precmd _shade_prompt
VIRTUAL_ENV_DISABLE_PROMPT=1
_c='%F{#8587ad}'
PROMPT=$'%{\n%}'"$_c╭─ ▲ %B%(!.%F{1}.$_c)%n%b$_c@%m%f  %B%~%b\${vcs_info_msg_0_}\${VIRTUAL_ENV:+ %F{3\}[\${VIRTUAL_ENV:t}]%f}"$'\n'"$_c╰─%(!.%F{1}#.%(?.$_c.%F{1})❯)%f "
RPROMPT='$_shade_right'
unset _c

# ---- the command turns green when it exists, red when it does not; the end
# of a line typed before shows in gray, the right arrow takes it
ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE='fg=244'
[[ -r /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh ]] && source /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh
[[ -r /etc/zsh_command_not_found ]] && source /etc/zsh_command_not_found
_shade_words() {
    (( CURRENT == 2 )) || return
    if [[ ${LC_ALL:-${LC_MESSAGES:-$LANG}} == fr* ]]; then compadd outils audit accueil aide; else compadd tools audit welcome help; fi
}
compdef _shade_words shade

[[ -r ~/.zshrc ]] && source ~/.zshrc
# last, as its authors ask
[[ -r /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ]] && source /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh

# the welcome, in a new tab only: not in a shell inside a shell
if [[ -n $_shade_new && ! -e ~/.config/raye-shade/no-welcome ]] && (( COLUMNS >= 70 && $+commands[shade] )); then shade; fi
unset _shade_new
