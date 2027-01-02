<#
.SYNOPSIS
    Deploys one Skillable audience's infrastructure and initializes its assets.
.DESCRIPTION
    Uses the existing Azure CLI identity and the explicitly supplied destination.
    Initialize.ps1 performs the audience-specific installation and acceptance checks.
.PARAMETER SubscriptionId
    Subscription containing the existing Skillable resource group.
.PARAMETER ResourceGroup
    Existing, audience-appropriate Skillable resource group.
.PARAMETER Region
    Azure region for the lab resources, for example eastus2. Regions in $blockedRegions are refused.
.EXAMPLE
    .\Deploy.ps1 -SubscriptionId '<subscription-id>' -ResourceGroup 'Starter_Group01' -Region 'eastus2'
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [guid]$SubscriptionId,

    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$ResourceGroup,

    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$Region
)

$ErrorActionPreference = 'Stop'
# Regions where this lab cannot be deployed; filled in when the package is built.
$blockedRegions = @()
$location = ($Region -replace '\s', '').ToLowerInvariant()
if ($blockedRegions -contains $location) {
    throw "This lab cannot be deployed to '$location'. Choose a region outside: $($blockedRegions -join ', ')"
}
$audience = Split-Path -Path $PSScriptRoot -Leaf
if ($audience -eq 'Challenger Assets') {
    if ($ResourceGroup -notmatch '^Starter_Group0[1-5]$') {
        throw 'Challenger deployment requires Starter_Group01 through Starter_Group05.'
    }
} elseif ($audience -eq 'Coach Assets') {
    if ($ResourceGroup -ine 'Solution_Group') {
        throw 'Coach deployment requires Solution_Group.'
    }
} else {
    throw 'Run this script from its Challenger Assets or Coach Assets folder.'
}

$template = Join-Path $PSScriptRoot 'azuredeploy.json'
$initializer = Join-Path $PSScriptRoot 'Initialize.ps1'
foreach ($required in @($template, $initializer)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required deployment file is missing: $required"
    }
}
if (-not (Get-Command -Name az -ErrorAction SilentlyContinue)) {
    throw 'Azure CLI is required. Sign in through the approved procedure before deployment.'
}

$target = "$SubscriptionId/$ResourceGroup"
if ($PSCmdlet.ShouldProcess($target, "Deploy $audience and initialize its assets")) {
    & az group show --subscription "$SubscriptionId" --name $ResourceGroup --output none --only-show-errors
    if ($LASTEXITCODE -ne 0) { throw 'The target resource group could not be verified.' }
    $arguments = @(
        'deployment', 'group', 'create', '--subscription', "$SubscriptionId",
        '--resource-group', $ResourceGroup, '--template-file', $template, '--output', 'none', '--only-show-errors'
    )
    $parameters = Join-Path $PSScriptRoot 'azuredeploy.parameters.json'
    if (Test-Path -LiteralPath $parameters -PathType Leaf) {
        $arguments += @('--parameters', "@$parameters")
    }
    $arguments += @('--parameters', "region=$location")
    & az @arguments
    if ($LASTEXITCODE -ne 0) { throw 'Azure resource deployment failed; initialization was not run.' }
    & $initializer -SubscriptionId $SubscriptionId -ResourceGroup $ResourceGroup
    if (-not $?) { throw 'Audience initialization failed.' }
    if ($LASTEXITCODE -ne 0) { throw 'Audience initialization returned a failed native exit code.' }
}
