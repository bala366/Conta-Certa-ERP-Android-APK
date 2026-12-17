$ErrorActionPreference='Stop'
$path=Join-Path $env:LOCALAPPDATA 'ContaCertaERP_Assinatura'
New-Item -ItemType Directory -Force -Path $path | Out-Null
$file=Join-Path $path 'CHAVE_PRIVADA_NAO_PUBLICAR.txt'
if (!(Test-Path -LiteralPath $file)) {
  $pw=[guid]::NewGuid().ToString('N')
  $cert=New-SelfSignedCertificate -Subject 'CN=Conta Certa ERP Android' -CertStoreLocation 'Cert:\CurrentUser\My' -KeyAlgorithm RSA -KeyLength 3072 -KeyExportPolicy Exportable -HashAlgorithm SHA256 -NotAfter (Get-Date).AddYears(35) -Type Custom -KeyUsage DigitalSignature
  $bytes=$cert.Export([System.Security.Cryptography.X509Certificates.X509ContentType]::Pfx,$pw)
  $secret=$pw+':'+[Convert]::ToBase64String($bytes)
  [IO.File]::WriteAllText($file,$secret,[Text.Encoding]::ASCII)
}
$value=[IO.File]::ReadAllText($file)
if ($value.Length -lt 500) { throw 'Arquivo de chave invalido. Recupere a copia original.' }
Set-Clipboard -Value $value
Write-Host "Chave copiada. Cole apenas no secret CONTA_CERTA_CHAVE do GitHub."
Write-Host "Guarde uma copia privada do arquivo em local seguro: $file"
Write-Host 'Use a mesma chave em todas as atualizacoes. Nao envie o arquivo para o repositorio.'
