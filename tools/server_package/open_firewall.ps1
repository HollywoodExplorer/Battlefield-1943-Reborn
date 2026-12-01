# Battlefield 1943 Reborn server: lets players in through Windows Firewall (run once, as an administrator; a hosted
# server such as Windows Server blocks incoming connections by default). The main backend's ports only matter on the
# PC that runs it (the official servers).
#   -Ports "UDP:18350,TCP:18295": more ports than the usual ones (the manager's Open firewall button gives every port its
#   servers and pages use, 30 Nov 2026: a server given another port was left closed). -DryRun: says the rules only.
param([string]$Ports = '', [switch]$DryRun)
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin -and -not $DryRun) {
    $again = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $MyInvocation.MyCommand.Path + '"'))
    if ($Ports) { $again += @('-Ports', ('"' + $Ports + '"')) }
    Start-Process powershell -Verb RunAs -ArgumentList $again
    return
}
$rules = @(
    # The usual ports of the servers: UDP 18300 for the first, 18301 for the second and on (server/manager.py, at most
    # 16; a server given another port in the manager needs that one opened by hand).
    @{ Name = 'Battlefield 1943 Reborn servers (UDP 18300 to 18315)'; Protocol = 'UDP'; Port = '18300-18315' },
    @{ Name = 'Battlefield 1943 Reborn backend login (TCP 18241)'; Protocol = 'TCP'; Port = 18241 },
    @{ Name = 'Battlefield 1943 Reborn backend games (TCP 18246)'; Protocol = 'TCP'; Port = 18246 },
    @{ Name = 'Battlefield 1943 Reborn backend server list (TCP 18250)'; Protocol = 'TCP'; Port = 18250 },
    # The public stats page (the manager's Dashboard, when its owner turns it on; docs/DASHBOARD.md)
    @{ Name = 'Battlefield 1943 Reborn public stats page (TCP 18290)'; Protocol = 'TCP'; Port = 18290 })
# The given ports outside the usual ones, a rule each.
$usual = @{ 'TCP' = @(18241, 18246, 18250, 18290); 'UDP' = @(18300..18315) }
foreach ($item in ($Ports -split ',' | Where-Object { $_ -match '^\s*(UDP|TCP):(\d{1,5})\s*$' })) {
    $null = $item -match '^\s*(UDP|TCP):(\d{1,5})\s*$'
    $proto = $Matches[1]; $port = [int]$Matches[2]
    if ($port -lt 1 -or $port -gt 65535 -or $usual[$proto] -contains $port) { continue }
    $rules += @{ Name = "Battlefield 1943 Reborn ($proto $port)"; Protocol = $proto; Port = $port }
}
if ($DryRun) {
    foreach ($r in $rules) { '{0}: {1} {2}' -f $r.Name, $r.Protocol, $r.Port }
    return
}
foreach ($r in $rules) {
    if (-not (Get-NetFirewallRule -DisplayName $r.Name -ErrorAction SilentlyContinue)) {
        New-NetFirewallRule -DisplayName $r.Name -Direction Inbound -Action Allow -Protocol $r.Protocol -LocalPort $r.Port | Out-Null
    }
}
Add-Type -AssemblyName System.Windows.Forms
$more = ($rules | Select-Object -Skip 5 | ForEach-Object { '{0} {1}' -f $_.Protocol, $_.Port }) -join ', '
[System.Windows.Forms.MessageBox]::Show(('Windows Firewall now lets players in (TCP 18241, 18246, 18250, 18290; UDP 18300 to 18315' + $(if ($more) { '; ' + $more } else { '' }) + ').'), 'Battlefield 1943 Reborn Server') | Out-Null
