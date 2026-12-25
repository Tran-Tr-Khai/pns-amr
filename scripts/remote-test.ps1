[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ProjectPath,
    [string]$HostName = $(if ($env:PNS_AMR_HOST) { $env:PNS_AMR_HOST } else { 'mro-rasp-02' }),
    [string]$UserName = $(if ($env:PNS_AMR_USER) { $env:PNS_AMR_USER } else { 'admin' }),
    [switch]$UseSudo,
    [switch]$SkipSimulation,
    [string[]]$SshOption = @()
)
$ErrorActionPreference = 'Stop'
if ($ProjectPath -notmatch '^/[A-Za-z0-9_./-]+$') { throw 'ProjectPath must be an absolute POSIX path without shell metacharacters.' }
$target = "$UserName@$HostName"
$knownHosts = if ($env:PNS_AMR_KNOWN_HOSTS) { $env:PNS_AMR_KNOWN_HOSTS } else { Join-Path ([System.IO.Path]::GetTempPath()) 'pns-amr-known_hosts' }
$sshArgs = @('-4', '-o', 'ConnectTimeout=8', '-o', 'StrictHostKeyChecking=accept-new', '-o', "UserKnownHostsFile=$knownHosts")
foreach ($option in $SshOption) { $sshArgs += @('-o', $option) }
if ($UseSudo) { $sshArgs += '-tt' }
$dockerCommand = if ($UseSudo) { 'sudo docker' } else { 'docker' }
$validation = 'source /opt/ros/jazzy/setup.bash && source /workspace/robot_ws/install/setup.bash && cd /workspace/robot_ws && colcon test --event-handlers console_direct+ && colcon test-result --verbose'
if (-not $SkipSimulation) { $validation += ' && cd /workspace && bash scripts/test_simulation.sh' }
$remoteCommand = "cd '$ProjectPath' && if ! command -v docker >/dev/null 2>&1; then echo 'BLOCKED: docker command is unavailable on target host' >&2; exit 20; elif $dockerCommand compose version >/dev/null 2>&1; then $dockerCommand compose run --rm --env ROS_DOMAIN_ID=197 --env ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST amr bash -lc '$validation'; elif command -v docker-compose >/dev/null 2>&1; then docker-compose run --rm --env ROS_DOMAIN_ID=197 --env ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST amr bash -lc '$validation'; else $dockerCommand run --rm --network host --ipc host --volume '${ProjectPath}:/workspace' --workdir /workspace --env ROS_DOMAIN_ID=197 --env ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST pns-amr-ros2:jazzy bash -lc '$validation'; fi"
& ssh @sshArgs $target $remoteCommand
exit $LASTEXITCODE
