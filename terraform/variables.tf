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

variable "cloudflare_token" {
  type        = string
  sensitive   = true
  description = "Cloudflare Token for designated zone"
}

variable "cloudflare_zone_id" {
  type        = string
  description = "Zone ID for domain"
  default     = "b188a642f24a1fc28222d561d042b25b"
}
