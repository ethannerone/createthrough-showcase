# HCP Terraform. Organization and workspace come from the environment so the
# repository is not pinned to one org:
#
#   export TF_CLOUD_ORGANIZATION=your-org
#   export TF_WORKSPACE=prod
#   terraform init
#
# A VCS-connected workspace sets both itself and runs plan/apply on push.
terraform {
  cloud {}
}
