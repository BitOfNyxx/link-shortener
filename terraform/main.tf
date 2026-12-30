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

resource "azurerm_container_app_environment" "environment" {
  name                = "cae-linkshortener-ukw"
  location            = azurerm_resource_group.project.location
  resource_group_name = azurerm_resource_group.project.name

  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }
}

resource "azurerm_container_app" "lsapp" {
  name                         = "ca-linkshortener-ukw"
  container_app_environment_id = azurerm_container_app_environment.environment.id
  resource_group_name          = azurerm_resource_group.project.name
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"

  template {
    container {
      name   = "link-shortener"
      image  = "ghcr.io/bitofnyxx/link-shortener:d13af985286f3aa3e945b92e3384afd00c30f25316976ff6fe51e3ce8c943bd5"
      cpu    = 0.25
      memory = "0.5Gi"
      env {
        name        = "API_KEY"
        secret_name = "api-key"
      }
    }
    min_replicas = 0
    max_replicas = 1
  }

  ingress {
    external_enabled = true
    target_port      = 8000
    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  identity {
    type = "SystemAssigned"
  }

  secret {
    name  = "api-key"
    value = var.api_key
  }

  lifecycle {
    ignore_changes = [template[0].container[0].image]
  }
}

resource "azurerm_role_assignment" "systemRoles" {
  scope                = azurerm_storage_account.storageaccount.id
  role_definition_name = "Storage Table Data Contributor"
  principal_id         = azurerm_container_app.lsapp.identity[0].principal_id
}
