# Link shortener

A small link shortener written in Python and hosted on Azure, with everything it runs on built in Terraform. I'm building it to learn how to take an app from my own machine to a live service.

> **Status:** live on Azure. New versions are tested and published by GitHub Actions, but I still deploy them by hand with Terraform. Automatic deploys and my own domain are next.

## How it works

```mermaid
graph LR
    visitor["Visitor"] -->|"GET /abc123"| app
    me["Me"] -->|"POST /links<br/>with an API key"| app
    app["Flask app<br/>Azure Container Apps"] -->|managed identity| table["Links<br/>Azure Table Storage"]
```

| Request | What it does | Response |
| --- | --- | --- |
| `GET /<code>` | Looks up the code and redirects to the full link | `302`, or `404` if the code doesn't exist |
| `POST /links` | Saves a link under a new random code. Needs an API key. | The new code, or `401` if the key is wrong |

Anyone can follow a link, but only someone with the API key can create one. Codes are six random characters, and the app checks that a code is free before using it.

Create a link:

```bash
curl -d "url=https://example.com" -H "X-API-Key: YOUR_KEY" https://YOUR_APP_ADDRESS/links
```

## How the code is organised

| Path | What it does |
| --- | --- |
| `src/link_shortener/web.py` | The web routes and the API key check |
| `src/link_shortener/codes.py` | Makes the random codes |
| `src/link_shortener/storage.py` | Saves links to Azure Table Storage and reads them back |
| `tests/` | Tests, which use a fake version of the storage so they never touch Azure |
| `Dockerfile` | Builds the container image, which runs the app with gunicorn |
| `terraform/` | Everything in Azure: storage, the Container App and its permissions |
| `.github/workflows/ci.yml` | Checks each change and publishes the image |

## Run the tests

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python and everything else. You don't need an Azure account.

```bash
git clone https://github.com/BitOfNyxx/link-shortener.git
cd link-shortener
uv run pytest
```

## Set up your own copy

You need [Terraform](https://developer.hashicorp.com/terraform/install), the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) and an Azure subscription.

**1. Change the names that are specific to me:**

- The storage account name has to be unique across Azure. Change `stlsnyxx01` in `terraform/main.tf`, and in the address in `src/link_shortener/storage.py`.
- The `backend` block in `terraform/providers.tf` points at my state storage, which only I can use. Delete the block to keep the state on your own machine, or point it at your own storage.
- The storage address is part of the image, so you also need to publish your own image and change `image` in `terraform/main.tf`. The pipeline publishes one if you put your GitHub username in the tags in `ci.yml`. Make the package public so that Azure can download it.

**2. Choose an API key.** Generate one with `openssl rand -hex 32`, then put it in a file called `terraform/terraform.tfvars`, which Git ignores:

```hcl
api_key = "your-key"
```

**3. Sign in and create everything:**

```bash
az login
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)
cd terraform
terraform init
terraform plan
terraform apply
```

Terraform prints the app's address at the end. If links give a `500` error at first, wait a few minutes, because the app's permission to use the table can take a while to start working.

### Run the app on your own machine

This uses the real table in Azure, so create everything above first. Your own account also needs access to the table, and being Owner of the subscription isn't enough. Use your storage account's name here:

```bash
az role assignment create \
  --assignee-object-id "$(az ad signed-in-user show --query id -o tsv)" \
  --assignee-principal-type User \
  --role "Storage Table Data Contributor" \
  --scope "$(az storage account show --name YOUR_STORAGE_ACCOUNT --resource-group rg-linkshortener-ukw --query id -o tsv)"
```

From the main folder, create a file called `.env`, which Git also ignores, containing `API_KEY=your-key`. Then start the app:

```bash
uv run --env-file .env gunicorn --bind 127.0.0.1:8000 link_shortener.web:app
```

## Pipeline

Changes to `main` go through a pull request, and `lint`, `test` and `build` all have to pass before it can be merged.

| Job | What it does | When it runs |
| --- | --- | --- |
| `lint` | Checks the style and formatting with ruff | Pull requests and `main` |
| `test` | Runs the tests with pytest | Pull requests and `main` |
| `build` | Checks that the container image builds | After `lint` and `test` pass |
| `publish` | Publishes the image to `ghcr.io/bitofnyxx/link-shortener`, for Intel/AMD and ARM | `main` only, after `build` passes |

Each image is tagged `latest` and with the full ID of the commit it was built from.

To deploy a new version, I change the image tag in `terraform/main.tf` and run `terraform apply`. Going back to an older version works the same way.

## Cost

It should cost little or nothing for personal use. The app shuts down when nobody is using it, and light use fits within the free monthly allowance for Azure Container Apps. Table Storage costs pennies for this amount of data. It never runs more than one copy, which limits what a sudden rush of traffic could cost.

## Decisions

- **Container Apps instead of a VM.** It can scale down to nothing, handles HTTPS, and leaves no server to patch. The trade-off is that the first visit after a quiet spell takes a few seconds longer.
- **Table Storage instead of a SQL database.** The app only ever looks up one link by its code, which is what Table Storage is good at, and it's much cheaper than keeping a database running.
- **No storage passwords.** The app signs in with a managed identity, which only has access to the data in this project's storage account. Shared keys are turned off, so there isn't one to leak.
- **Deploying an exact version.** Terraform uses the image tagged with the commit ID rather than `latest`, so it's always clear which version is running.
- **Fake storage in the tests.** They run quickly, need no access to Azure, and don't fill the real table with test links.

## Next steps

- [x] Store links in Azure so they survive a restart
- [x] Host the app on Azure Container Apps
- [ ] Deploy automatically when a pull request is merged
- [ ] Use my own domain
