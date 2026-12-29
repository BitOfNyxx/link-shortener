locals {
  # Define tags which can be applied to multiple resources
  tags = {
    owner       = "nyxx",
    project     = "link-shortener"
    environment = "prod"
  }
}
