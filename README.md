# Link shortener

A small link shortener written in Python and hosted on Azure, with everything it runs on built in Terraform. I'm building it to learn how to take an app from my own machine to a live service.

> **Status:** live at `go.bitofnyxx.me`. When I merge a pull request, GitHub Actions tests the new version, publishes it and puts it live.

## How it works

```mermaid
graph LR
    visitor["Visitor"] -->|"GET go.bitofnyxx.me/abc123"| app
    me["Me"] -->|"GET and POST /new<br/>with an API key"| app
    app["Flask app<br/>Azure Container Apps"] -->|managed identity| table["Links<br/>Azure Table Storage"]
```

| Request | What it does | Response |
| --- | --- | --- |
| `GET /<code>` | Looks up the code and redirects to the full link | `302`, or `404` if the code doesn't exist |
| `GET /` | Shows a short page about the project | `200` |
| `GET /new` | Shows a form for making a link | `200` |
| `POST /new` | Saves the link from the form under a new random code. Needs the API key. | A page with the short link, `401` if the key is wrong, or `400` if the link isn't valid |
| `POST /links` | Does the same for scripts, with the key in a header | The new code, `401` or `400` |

Anyone can follow a link, but only someone with the API key can create one. Codes are six random characters, and the app checks that a code is free before using it.

The easiest way to make a link is the form at `/new`, where a password manager can fill in the key. From a terminal:

```bash
curl -d "url=https://example.com" -H "X-API-Key: YOUR_KEY" https://go.bitofnyxx.me/links
```

## How the code is organised

| Path | What it does |
| --- | --- |
| `src/link_shortener/web.py` | The web routes, and the checks on the API key and the links |
| `src/link_shortener/templates/` | The HTML pages |
| `src/link_shortener/static/` | The styling, the icon and the copy button |
| `src/link_shortener/codes.py` | Makes the random codes |
| `src/link_shortener/storage.py` | Saves links to Azure Table Storage and reads them back |
| `tests/` | Tests, which use a fake version of the storage so they never touch Azure |
| `Dockerfile` | Builds the container image, which runs the app with gunicorn |
| `terraform/` | Everything in Azure (storage, the Container App, identities and permissions), and the DNS records in Cloudflare |
| `.github/workflows/ci.yml` | Checks each change, then publishes and deploys it |
| `.github/dependabot.yml` | Opens pull requests when the packages, actions or images have updates |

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

**2. Choose a domain.** I use a subdomain whose DNS is on Cloudflare:

- Change `go.bitofnyxx.me` in `terraform/dns.tf` to your own subdomain, and the default of `cloudflare_zone_id` in `terraform/variables.tf` to your domain's Zone ID. Cloudflare shows the Zone ID right next to the Account ID, so check you have the right one.
- Create a [Cloudflare API token](https://dash.cloudflare.com/profile/api-tokens) from the **Edit zone DNS** template, limited to that domain.

To skip this and use the address Azure gives you, delete `terraform/dns.tf`, and remove the Cloudflare parts of `providers.tf` and `variables.tf`.

**3. Choose an API key.** Generate one with `openssl rand -hex 32`, then put it in a file called `terraform/terraform.tfvars`, which Git ignores. The Cloudflare token goes in the same file:

```hcl
api_key          = "your-key"
cloudflare_token = "your-token"
```

**4. Sign in and create everything:**

```bash
az login
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)
cd terraform
terraform init
terraform plan
terraform apply
```

The certificate can take several minutes, because it's only issued once the DNS records have been checked. Terraform prints the address Azure gave the app at the end. If links give a `500` error at first, wait a few minutes, because the app's permission to use the table can take a while to start working.

**5. Attach the certificate to your domain.** Terraform creates both but doesn't join them together, so this is needed once, and again if you ever rebuild everything:

```bash
az containerapp hostname bind --hostname YOUR_DOMAIN --name ca-linkshortener-ukw \
  --resource-group rg-linkshortener-ukw --environment cae-linkshortener-ukw
```

Azure renews the certificate by itself after that.

Running `terraform destroy` deletes the stored links too.

### Let the pipeline deploy it

In `terraform/github.tf`, change `subject` to match your repository. For a repository created after 15 July 2026, it includes the ID numbers of your account and repository, which `gh api repos/YOUR_NAME/link-shortener --jq '.owner.id, .id'` prints.

Then add three Actions secrets to your repository: `AZURE_CLIENT_ID`, which is the client ID of the `id-linkshortener-deploy` identity, `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID`. If you change the names of the app or resource group, change them in `ci.yml` too.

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
| `deploy` | Tells the Container App to run the new image | `main` only, after `publish` passes |

Each image is tagged `latest` and with the full ID of the commit it was built from.

There is no Azure password stored in GitHub. The `deploy` job signs in with OpenID Connect: GitHub gives it a short-lived signed token, and Azure accepts it only from this repository's `main` branch. That identity can manage Container Apps in this project's resource group, but it has no access to the stored links.

To undo a bad release, I revert its pull request, and the pipeline deploys the result like any other change.

Terraform creates the app but ignores later changes to its image, so running `terraform apply` doesn't undo a deploy.

## Cost

It should cost little or nothing for personal use. The app shuts down when nobody is using it, and light use fits within the free monthly allowance for Azure Container Apps. Table Storage costs pennies for this amount of data. It never runs more than one copy, which limits what a sudden rush of traffic could cost.

## Decisions

- **Container Apps instead of a VM.** It can scale down to nothing, handles HTTPS, and leaves no server to patch. The trade-off is that the first visit after a quiet spell takes a few seconds longer.
- **Table Storage instead of a SQL database.** The app only ever looks up one link by its code, which is what Table Storage is good at, and it's much cheaper than keeping a database running.
- **No storage passwords.** The app signs in with a managed identity, which only has access to the data in this project's storage account. Shared keys are turned off, so there isn't one to leak.
- **Checking what comes in.** Links have to start with `http://` or `https://`, so nobody ends up at something like a `javascript:` address. Anything that couldn't be a code gets a `404` without a table lookup. The pages only load files from this site, and other sites can't embed them.
- **Asking for the key every time.** The form needs the key for each link instead of keeping me signed in. That leaves no login session to steal or misuse, and my password manager fills it in anyway.
- **Terraform for the setup, the pipeline for the version.** Terraform manages the things that rarely change, and the pipeline only changes which image is running. That way the pipeline doesn't need permission to change everything else.
- **Deploying an exact version.** The pipeline deploys the image tagged with the commit ID rather than `latest`, so it's always clear which version is running.
- **DNS in Terraform, and straight to Azure.** The DNS records use the app's address and verification code directly, so there is nothing to copy across by hand. Visitors don't go through Cloudflare's proxy, because Azure's free certificate needs the domain to point straight at the app.
- **Fake storage in the tests.** They run quickly, need no access to Azure, and don't fill the real table with test links.

## Next steps

- [x] Store links in Azure so they survive a restart
- [x] Host the app on Azure Container Apps
- [x] Deploy automatically when a pull request is merged
- [x] Use my own domain
- [x] Make links from a web page instead of the terminal

## Use of AI

Claude, an AI assistant, wrote these parts, which I reviewed before merging:

- **The web pages:** the front page, the form at `/new` and the "Link not found" page, along with their Flask routes, the checks on keys and links, and the tests for them ([#11](https://github.com/BitOfNyxx/link-shortener/pull/11)).
- **The Dependabot config** ([#12](https://github.com/BitOfNyxx/link-shortener/pull/12)).
