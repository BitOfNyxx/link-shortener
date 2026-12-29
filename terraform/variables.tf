variable "location" {
  type        = string
  description = "Default location value for Azure resources"
  default     = "UK West"
}

variable "api_key" {
  type        = string
  sensitive   = true
  description = "API Key for creating links"

}
