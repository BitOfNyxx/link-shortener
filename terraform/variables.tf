variable "location" {
  type        = string
  description = "Default location value for Azure resources"
  default     = "UK West"
}

variable "api_key" {
  sensitive   = true
  description = "API Key for Managed Identity"

}
