[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ProjectPath,
    [string]$HostName = $(if ($env:PNS_AMR_HOST) { $env:PNS_AMR_HOST } else { 'mro-rasp-02' }),
    [string]$UserName = $(if ($env:PNS_AMR_USER) { $env:PNS_AMR_USER } else { 'admin' }),
    [string[]]$SshOption = @()
)
$ErrorActionPreference = 'Stop'
if ($ProjectPath -notmatch '^/[A-Za-z0-9_./-]+$') { throw 'ProjectPath must be an absolute POSIX path without shell metacharacters.' }
$target = "$UserName@$HostName"
$knownHosts = if ($env:PNS_AMR_KNOWN_HOSTS) { $env:PNS_AMR_KNOWN_HOSTS } else { Join-Path ([System.IO.Path]::GetTempPath()) 'pns-amr-known_hosts' }
$sshArgs = @('-o', 'ConnectTimeout=8', '-o', 'StrictHostKeyChecking=accept-new', '-o', "UserKnownHostsFile=$knownHosts")
foreach ($option in $SshOption) { $sshArgs += @('-o', $option) }
& ssh @sshArgs $target "cd '$ProjectPath' && docker compose logs --no-color --tail=500 amr"
exit $LASTEXITCODE
