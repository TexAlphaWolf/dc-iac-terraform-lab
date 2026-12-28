# A tiny, credential-free Terraform config for the lab: the local provider writes two files, one with
# safe permissions and one that is world-writable. tfaudit should flag only the world-writable one.
terraform {
  required_version = ">= 1.6"
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

resource "local_file" "good" {
  filename        = "${path.module}/out/good.txt"
  content         = "compliant"
  file_permission = "0644"
}

resource "local_file" "world" {
  filename        = "${path.module}/out/world.txt"
  content         = "world-writable"
  file_permission = "0777"
}
