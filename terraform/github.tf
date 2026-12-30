resource "azurerm_user_assigned_identity" "github" {
  name                = "id-linkshortener-deploy"
  location            = azurerm_resource_group.project.location
  resource_group_name = azurerm_resource_group.project.name
}

resource "azurerm_federated_identity_credential" "federatedcred" {
  name                      = "github-main"
  user_assigned_identity_id = azurerm_user_assigned_identity.github.id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = "https://token.actions.githubusercontent.com"
  subject                   = "repo:BitOfNyxx@288109112/link-shortener@1515779250:ref:refs/heads/main"
}

resource "azurerm_role_assignment" "githubRoles" {
  scope                = azurerm_resource_group.project.id
  role_definition_name = "Container Apps Contributor"
  principal_id         = azurerm_user_assigned_identity.github.principal_id
}
