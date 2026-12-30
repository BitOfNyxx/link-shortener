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
