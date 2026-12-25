[CmdletBinding()]
param(
    [string]$HostName = $(if ($env:PNS_AMR_HOST) { $env:PNS_AMR_HOST } else { 'mro-rasp-02' }),
    [string]$UserName = $(if ($env:PNS_AMR_USER) { $env:PNS_AMR_USER } else { 'admin' }),
    [string]$RemoteRoot = $(if ($env:PNS_AMR_REMOTE_ROOT) { $env:PNS_AMR_REMOTE_ROOT } else { '/home/admin/pns-amr-deploy' }),
    [ValidateSet('Scp', 'Git')][string]$Mode = 'Scp',
    [string]$GitRef = '',
    [string[]]$SshOption = @()
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$remoteDir = "$RemoteRoot/sprint01-$stamp"
$archivePath = Join-Path ([System.IO.Path]::GetTempPath()) "pns-amr-$stamp.zip"
$remoteArchive = "/tmp/pns-amr-$stamp.zip"
$target = "$UserName@$HostName"

if ($RemoteRoot -notmatch '^/[A-Za-z0-9_./-]+$') { throw 'RemoteRoot must be an absolute POSIX path without shell metacharacters.' }
if ($SshOption.Count -gt 0) { Write-Warning 'Each SshOption entry must be a single OpenSSH option; use SSH config for multiple options.' }

try {
    $excludedDirs = @('.git', '.aws', '.codex', '.vscode', '.idea', 'build', 'install', 'log', '__pycache__', '.pytest_cache', 'node_modules', '.venv', '.tmp_mcap', 'maps', 'recordings')
    $files = Get-ChildItem -LiteralPath $repoRoot -File -Recurse -Force | Where-Object {
        $relative = $_.FullName.Substring($repoRoot.Length).TrimStart('\', '/')
        $parts = $relative -split '[\\/]'
        $hasExcludedDirectory = @($parts | Where-Object { $excludedDirs -contains $_ }).Count -gt 0
        $isSecret = ($_.Name -match '(^\.env($|\.)|\.pem$|\.key$|^id_ed25519)' -and $_.Name -ne '.env.example')
        $isPhaseData = $relative -match '(^|[\\/])phase1_[^\\/]+([\\/]|$)'
        $isRecording = $_.Extension -ieq '.mcap'
        -not $hasExcludedDirectory -and -not $isSecret -and -not $isPhaseData -and -not $isRecording
    }
    if (-not $files) { throw 'No repository files found to deploy.' }
    $archive = [System.IO.Compression.ZipFile]::Open($archivePath, [System.IO.Compression.ZipArchiveMode]::Create)
    try {
        foreach ($file in $files) {
            $relative = $file.FullName.Substring($repoRoot.Length).TrimStart('\', '/') -replace '\\', '/'
            if ($file.Extension -ieq '.sh') {
                $shellText = [System.IO.File]::ReadAllText($file.FullName).Replace("`r`n", "`n").Replace("`r", "`n")
                $entry = $archive.CreateEntry($relative, [System.IO.Compression.CompressionLevel]::Optimal)
                $entryStream = $entry.Open()
                try {
                    $shellBytes = [System.Text.UTF8Encoding]::new($false).GetBytes($shellText)
                    $entryStream.Write($shellBytes, 0, $shellBytes.Length)
                } finally { $entryStream.Dispose() }
            } else {
                [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $file.FullName, $relative, [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null
            }
        }
    } finally { $archive.Dispose() }

    $knownHosts = if ($env:PNS_AMR_KNOWN_HOSTS) { $env:PNS_AMR_KNOWN_HOSTS } else { Join-Path ([System.IO.Path]::GetTempPath()) 'pns-amr-known_hosts' }
    $sshArgs = @('-4', '-o', 'ConnectTimeout=8', '-o', 'StrictHostKeyChecking=accept-new', '-o', "UserKnownHostsFile=$knownHosts")
    foreach ($option in $SshOption) { $sshArgs += @('-o', $option) }
    if ($Mode -eq 'Git') {
        $origin = (& git -C $repoRoot remote get-url origin).Trim()
        if ($LASTEXITCODE -ne 0 -or -not $origin) { throw 'Git mode requires a configured origin remote.' }
        if ($origin -notmatch '^[A-Za-z0-9_./:@+-]+$') { throw 'Git origin URL contains unsupported characters or embedded credentials.' }
        if ($origin -match '^https?://[^/]*@') { throw 'Git origin URL must not embed username/password credentials.' }
        if (-not $GitRef) {
            $GitRef = (& git -C $repoRoot symbolic-ref --short HEAD 2>$null).Trim()
            if (-not $GitRef) { throw 'Git mode on a detached checkout requires -GitRef.' }
        }
        if ($GitRef -notmatch '^[A-Za-z0-9._/-]+$') { throw 'GitRef contains unsupported characters.' }
        & ssh @sshArgs $target "mkdir -m 0750 -p '$RemoteRoot' && test ! -e '$remoteDir'"
        if ($LASTEXITCODE -ne 0) { throw 'SSH preflight failed or remote destination already exists; no remote file was overwritten.' }
        $remoteCommand = "git clone '$origin' '$remoteDir' && git -C '$remoteDir' checkout --detach '$GitRef'"
        & ssh @sshArgs $target $remoteCommand
        if ($LASTEXITCODE -ne 0) { throw "Remote Git deployment failed with exit code $LASTEXITCODE." }
    } else {
        & ssh @sshArgs $target "test ! -e '$remoteDir' && test ! -e '$remoteArchive'"
        if ($LASTEXITCODE -ne 0) { throw 'SSH preflight failed or remote destination already exists; no remote file was overwritten.' }
        & scp @sshArgs $archivePath "${target}:$remoteArchive"
        if ($LASTEXITCODE -ne 0) { throw "SCP failed with exit code $LASTEXITCODE." }
        $remoteCommand = "mkdir -m 0750 -p '$remoteDir' && python3 -m zipfile -e '$remoteArchive' '$remoteDir' && rm -f '$remoteArchive'"
        & ssh @sshArgs $target $remoteCommand
        if ($LASTEXITCODE -ne 0) { throw "Remote extraction failed with exit code $LASTEXITCODE. Archive remains in /tmp if extraction did not finish." }
    }
    Write-Output "Deployed to $target`:$remoteDir"
} finally {
    if (Test-Path -LiteralPath $archivePath) { Remove-Item -LiteralPath $archivePath -Force }
}
