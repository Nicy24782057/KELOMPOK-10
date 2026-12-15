param(
    [Parameter(Mandatory)][string]$RunId,
    [Parameter(Mandatory)][string]$ConfigVersion,
    [ValidateRange(1,86400)][int]$Jumlah = 10,
    [ValidateRange(1,3600)][int]$Interval = 2,
    [ValidateSet('lokal','gabungan')][string]$Mode = 'lokal',
    [ValidateSet('ya','tidak','tidak_diketahui')][string]$Mp4 = 'tidak_diketahui',
    [string]$Output
)
$ErrorActionPreference = 'Stop'
if (!$Output) { $Output = Join-Path $PSScriptRoot "../../evidence/S06/sumber-daya.csv" }
if (Test-Path $Output) {
    if (Import-Csv $Output | Where-Object run_id -eq $RunId) {
        throw "RunId sudah dipakai. Pilih ID baru agar sesi tidak tercampur."
    }
}
$drive = (Get-Item $PSScriptRoot).PSDrive.Name + ':'
$os = Get-CimInstance Win32_OperatingSystem
$cpu = (Get-CimInstance Win32_Processor).Name -join ' / '
$gpu = (Get-CimInstance Win32_VideoController).Name -join ' / '
for ($i=1; $i -le $Jumlah; $i++) {
    $start = [DateTime]::UtcNow
    $proc = Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'"
    $mem = Get-CimInstance Win32_OperatingSystem
    $disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$drive'"
    $net = Get-CimInstance Win32_PerfFormattedData_Tcpip_NetworkInterface
    # Mesin GPU tersibuk, dijumlahkan lintas proses pada mesin yang sama.
    $engines = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -ErrorAction SilentlyContinue
    $adapters = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory -ErrorAction SilentlyContinue
    $busy = $engines | Group-Object { $_.Name -replace '^pid_\d+_', '' } |
        ForEach-Object { ($_.Group | Measure-Object UtilizationPercentage -Sum).Sum } |
        Measure-Object -Maximum
    [pscustomobject]@{
        run_id=$RunId; mode=$Mode; config_version=$ConfigVersion; sample=$i
        start_utc=$start.ToString('o'); end_utc=[DateTime]::UtcNow.ToString('o')
        mp4_playing=$Mp4; os=$os.Caption; cpu=$cpu; cpu_pct=$proc.PercentProcessorTime
        ram_total_kib=$mem.TotalVisibleMemorySize
        ram_used_kib=$mem.TotalVisibleMemorySize-$mem.FreePhysicalMemory
        gpu=$gpu; gpu_peak_engine_pct=$busy.Maximum
        vram_used_bytes=$(if ($adapters) { ($adapters | Measure-Object DedicatedUsage -Sum).Sum })
        drive=$drive; disk_total_bytes=$disk.Size; disk_free_bytes=$disk.FreeSpace
        rx_bytes_s=$(if ($net) { ($net | Measure-Object BytesReceivedPersec -Sum).Sum })
        tx_bytes_s=$(if ($net) { ($net | Measure-Object BytesSentPersec -Sum).Sum })
    } | Export-Csv -Path $Output -Append -NoTypeInformation -Encoding UTF8
    if ($i -lt $Jumlah) { Start-Sleep -Seconds $Interval }
}
