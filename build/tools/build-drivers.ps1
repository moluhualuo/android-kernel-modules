[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$KernelOut,
    [string]$Target = 'android14-6.1-arm64-4k',
    [string]$Distribution = 'Ubuntu-26.04',
    [string]$LLVM = '1',
    [int]$Jobs = 8,
    [string]$Out,
    [string]$ReferenceModule,
    [switch]$PreflightOnly
)
$ErrorActionPreference = 'Stop'

function Convert-ToWslPath([string]$Value) {
    if ($Value.StartsWith('/')) { return $Value }
    $absolute = [System.IO.Path]::GetFullPath($Value)
    if ($absolute -notmatch '^([A-Za-z]):[\\/](.*)$') {
        throw "Use an absolute WSL path or a Windows drive path: $Value"
    }
    return '/mnt/' + $Matches[1].ToLowerInvariant() + '/' + $Matches[2].Replace('\', '/')
}

$tool = Convert-ToWslPath (Join-Path $PSScriptRoot 'driver_matrix.py')
$operation = if ($PreflightOnly) { 'preflight' } else { 'build' }
$arguments = @('-d', $Distribution, '--', 'python3', '-B', $tool, $operation,
               '--kernel-out', (Convert-ToWslPath $KernelOut), '--target', $Target, '--llvm', $LLVM)
if ($PreflightOnly) {
    $arguments += '--check-compiler'
} else {
    if ($Jobs -lt 1) { throw 'Jobs must be positive' }
    $arguments += @('--jobs', [string]$Jobs)
    if ($Out) { $arguments += @('--out', (Convert-ToWslPath $Out)) }
    if ($ReferenceModule) { $arguments += @('--reference-module', (Convert-ToWslPath $ReferenceModule)) }
}
& wsl.exe @arguments
exit $LASTEXITCODE
