resource "azurerm_resource_group" "project" {
  name     = "rg-linkshortener-ukw"
  location = var.location
  tags     = local.tags
}

resource "azurerm_storage_account" "storageaccount" {
  name                      = "stlsnyxx01"
  resource_group_name       = azurerm_resource_group.project.name
  location                  = azurerm_resource_group.project.location
  account_tier              = "Standard"
  account_replication_type  = "LRS"
  tags                      = local.tags
  shared_access_key_enabled = false
}

resource "azurerm_storage_table" "storagetable" {
  name               = "links"
  storage_account_id = azurerm_storage_account.storageaccount.id
}
