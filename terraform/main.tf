resource "azurerm_resource_group" "project" {
  name     = "rg-linkshortener-ukw"
  location = var.location
  tags     = local.tags
}
