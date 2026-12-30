resource "cloudflare_dns_record" "signpost" {
  zone_id = var.cloudflare_zone_id
  ttl     = 1
  type    = "CNAME"
  name    = "go.bitofnyxx.me"
  content = azurerm_container_app.lsapp.ingress[0].fqdn
  proxied = false
}

resource "cloudflare_dns_record" "proof" {
  zone_id = var.cloudflare_zone_id
  ttl     = 1
  type    = "TXT"
  name    = "asuid.go.bitofnyxx.me"
  content = "\"${azurerm_container_app.lsapp.custom_domain_verification_id}\""
}

resource "azurerm_container_app_custom_domain" "appDomain" {
  name             = "go.bitofnyxx.me"
  container_app_id = azurerm_container_app.lsapp.id
  lifecycle {
    ignore_changes = [certificate_binding_type, container_app_environment_certificate_id]
  }
  depends_on = [cloudflare_dns_record.proof, cloudflare_dns_record.signpost]
}

resource "azurerm_container_app_environment_managed_certificate" "managedCert" {
  name                         = "cert-go-bitofnyxx-me"
  container_app_environment_id = azurerm_container_app_environment.environment.id
  subject_name                 = cloudflare_dns_record.signpost.name
  domain_control_validation    = "CNAME"
  depends_on                   = [azurerm_container_app_custom_domain.appDomain]
}
