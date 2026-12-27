param([string]$Baslik = "Deepfake projesi", [string]$Metin = "Senden bir şey isteniyor.")
# Windows bildirimi (toast) + kısa uyarı sesi. Toast başarısız olursa görev çubuğu balonu denenir.
$ErrorActionPreference = "Stop"
try {
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
    [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
    $esc = [System.Security.SecurityElement]
    $xml = "<toast scenario='reminder'><visual><binding template='ToastGeneric'><text>$($esc::Escape($Baslik))</text><text>$($esc::Escape($Metin))</text></binding></visual><audio src='ms-winsoundevent:Notification.Reminder'/><actions><action content='Tamam' arguments='tamam' activationType='system'/></actions></toast>"
    $doc = New-Object Windows.Data.Xml.Dom.XmlDocument
    $doc.LoadXml($xml)
    $app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($doc))
    $yol = "toast"
} catch {
    Add-Type -AssemblyName System.Windows.Forms
    $n = New-Object System.Windows.Forms.NotifyIcon
    $n.Icon = [System.Drawing.SystemIcons]::Warning
    $n.Visible = $true
    $n.ShowBalloonTip(15000, $Baslik, $Metin, [System.Windows.Forms.ToolTipIcon]::Warning)
    Start-Sleep 6
    $n.Dispose()
    $yol = "balon"
}
try { [System.Media.SystemSounds]::Exclamation.Play(); Start-Sleep -Milliseconds 400; [console]::Beep(880, 250); [console]::Beep(1175, 300) } catch {}
Write-Output "bildirim: $yol"
