# A real IaC lab: Terraform (local provider, no cloud credentials) produces a plan, and tfaudit audits
# it. Providers are fetched at build time so the plan runs offline at run time.
FROM python:3.13-slim

ARG TERRAFORM_VERSION=1.9.8
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates unzip \
    && curl -fsSL -o /tmp/tf.zip \
        "https://releases.hashicorp.com/terraform/${TERRAFORM_VERSION}/terraform_${TERRAFORM_VERSION}_linux_amd64.zip" \
    && unzip /tmp/tf.zip -d /usr/local/bin \
    && rm /tmp/tf.zip \
    && apt-get purge -y unzip \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir .

COPY lab/tf /lab/tf
COPY lab/run_lab.sh /usr/local/bin/run_lab.sh
RUN chmod +x /usr/local/bin/run_lab.sh \
    && terraform -chdir=/lab/tf init -input=false

WORKDIR /work
CMD ["/usr/local/bin/run_lab.sh"]
