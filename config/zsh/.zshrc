source /usr/share/zsh/plugins/zsh-autocomplete/zsh-autocomplete.plugin.zsh
source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
export SSH_ASKPASS=/usr/lib/seahorse/ssh-askpass
eval "$(mcfly init zsh)"
eval "$(starship init zsh)"
eval "$(zoxide init --cmd cd zsh)"
# - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
export SUDO_PROMPT="$(tput setaf 6)Password for$(tput sgr0) $(tput setaf 3)%p$(tput sgr0): "
HISTSIZE=10000
SAVEHIST=10000
HISTORY_IGNORE="(ls|ls *|exit|)"
setopt hist_ignore_all_dups
setopt hist_ignore_space
setopt inc_append_history
alias ls='eza -a --icons=always'
alias ll='eza -al --icons=always'
alias lt='eza -a --tree --level=1 --icons=always'
alias shutdown='systemctl poweroff'
alias grep='grep --color=auto'
alias cx='chmod +x'
alias lg='lazygit'
alias st='systemctl-tui'
alias sst='sudo systemctl-tui'
alias dotsync='~/.local/bin/dotsync/dotsync.py'
export PATH="$PATH:/home/nick/Polka/local/bin"
function y() {
	local tmp="$(mktemp -t "yazi-cwd.XXXXXX")" cwd
	command yazi "$@" --cwd-file="$tmp"
	IFS= read -r -d '' cwd < "$tmp"
	[ "$cwd" != "$PWD" ] && [ -d "$cwd" ] && builtin cd -- "$cwd"
	rm -f -- "$tmp"
}
