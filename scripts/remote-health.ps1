[CmdletBinding()]
param(
    [string]$HostName = $(if ($env:PNS_AMR_HOST) { $env:PNS_AMR_HOST } else { 'mro-rasp-02' }),
    [string]$UserName = $(if ($env:PNS_AMR_USER) { $env:PNS_AMR_USER } else { 'admin' }),
    [string[]]$SshOption = @()
)
$ErrorActionPreference = 'Stop'
$target = "$UserName@$HostName"
$knownHosts = if ($env:PNS_AMR_KNOWN_HOSTS) { $env:PNS_AMR_KNOWN_HOSTS } else { Join-Path ([System.IO.Path]::GetTempPath()) 'pns-amr-known_hosts' }
$sshArgs = @('-o', 'ConnectTimeout=8', '-o', 'StrictHostKeyChecking=accept-new', '-o', "UserKnownHostsFile=$knownHosts")
foreach ($option in $SshOption) { $sshArgs += @('-o', $option) }
$remoteCommand = @'
printf 'HOST '; hostname
printf 'OS '; . /etc/os-release; printf '%s\n' "$PRETTY_NAME"
printf 'ARCH '; uname -m
printf 'CPU '; awk -F: '/model name|Hardware/ {gsub(/^ +/, "", $2); print $2; exit}' /proc/cpuinfo
printf 'MEMORY '; awk '/MemTotal|MemAvailable/ {printf "%s=%.2fGiB ", $1, $2/1048576} END {print ""}' /proc/meminfo
printf 'TEMPERATURE '; for f in /sys/class/thermal/thermal_zone*/temp; do if [ -r "$f" ]; then awk '{printf "%.1fC\n", $1/1000; exit}' "$f"; break; fi; done
df -h /
if command -v docker >/dev/null 2>&1; then docker info --format 'DOCKER {{.ServerVersion}}'; docker ps --format 'CONTAINER {{.Names}} {{.Image}} {{.Status}}'; else printf 'BLOCKED docker command unavailable\n'; exit 20; fi
'@
& ssh @sshArgs $target $remoteCommand
exit $LASTEXITCODE
