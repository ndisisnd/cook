---
name: kubernetes
description: Kubernetes manifest standards for plain YAML, Kustomize and Helm charts. Use when writing or reviewing Kubernetes workloads, RBAC, probes, resource limits, Ingress or Gateway API routes, Secrets, Kustomize overlays or Helm templates.
metadata:
  targets: "Kubernetes 1.36–1.38 · Gateway API v1 · Helm 4 (3 still common) · Kustomize 5"
  last_reviewed: 2026-12-23
  triggers:
    files:
      - '**/Chart.yaml'
      - '**/kustomization.yaml'
      - '**/kustomization.yml'
    keywords:
      - kubernetes
      - k8s
      - kubectl
      - kustomize
      - helm chart
---

# Kubernetes

This shelf covers plain manifests, Kustomize and Helm charts. Image builds and pipelines live in `global/refs/cicd.md`; Helm and Kustomize detail lives in `refs/helm-kustomize.md`.

## Tools first

Render first when the project uses Helm or Kustomize (`helm template .`, `kustomize build <dir>`), then check the output with `kubeconform -strict -kubernetes-version <x.y.z>` if it is available, using the version of the target cluster. Custom resources need their own `-schema-location`; `-ignore-missing-schemas` skips them, so say that they were not checked. A schema check does not judge security, probes or selectors, so the rules below still apply.

## Critical — Container security

- **Set the restricted security context on every workload.** Set `runAsNonRoot: true` and `seccompProfile.type: RuntimeDefault` once on the Pod. Set `allowPrivilegeEscalation: false` and `capabilities.drop: [ALL]` on every container, including init containers, because those two fields do not exist at Pod level. Add back only `NET_BIND_SERVICE`, and only for a process that must listen on a port below 1024.
- **Add a numeric `runAsUser` when the image names its user instead of numbering it.** With `runAsNonRoot: true`, the kubelet cannot verify a user such as `nginx`, and the container does not start. Take the number from the image; do not guess it. If the image only works as root, say so and propose a non-root image instead of shipping a Pod that cannot start.
- **Set `readOnlyRootFilesystem: true` on each container, and mount an `emptyDir` at every path the app writes to**, such as `/tmp` or a cache directory. Find those paths before you turn it on, because a missed one breaks the app at runtime.

## Critical — Secrets and cluster access

- **Never commit a Secret manifest, a Helm values file or a Kustomize `secretGenerator` input that holds real values.** Base64 is an encoding, not encryption, so anyone who can read the repository can read the Secret. Use the external-secrets or sealed-secrets tool the project already has; if it has none, reference a Secret by name and say that it must be created outside the repository.
- **Grant access with a Role and RoleBinding before a ClusterRole and ClusterRoleBinding, and never use `*` for verbs, resources or API groups.** Treat `list` and `watch` on Secrets as full read access, because their responses include the contents.
- **Give each workload its own ServiceAccount, and set `automountServiceAccountToken: false` unless the workload calls the Kubernetes API.** Operators, controllers and some sidecars do call it, so check before turning the token off.

## Critical — Changes that cause outages

- **Make the liveness probe check only the process itself, never a database or another service.** A failed liveness probe restarts the container, so one slow dependency can restart every replica at once. Put checks of required dependencies in the readiness probe, which only stops traffic. Give a readiness probe to anything that receives traffic, and a startup probe to anything that starts slowly.
- **Never change the selector of a live Deployment.** It is immutable, so the apply fails, and the way around it is to delete and recreate the Deployment, which causes downtime by default. Keep labels that change, such as the version, out of selectors and only on the Pod template. If a selector really must change, explain the cost and ask first.
- **Leave `spec.replicas` out of the manifest when an autoscaler manages the workload.** Otherwise every apply resets the replica count and fights the autoscaler. Removing the field from a live workload can drop it to one replica for a moment, so warn about that when you do it.

## Critical — Traffic entry

- **Do not add Ingress NGINX (`kubernetes/ingress-nginx`) to new work.** It was retired in March 2026 and gets no more security fixes. Use Gateway API (`gateway.networking.k8s.io/v1`) when its CRDs and a controller are installed in the cluster; otherwise use Ingress with a maintained controller. If the project already runs Ingress NGINX, flag it, but do not migrate unasked. The NGINX Ingress Controller from F5 (`nginx/kubernetes-ingress`) is a separate product, so check which one is in use.

## Major — Images, resources and API versions

- **Never use `:latest` or an image without a tag.** Use a fixed version tag, and add the digest for production when the project has a way to keep it updated. Never invent a digest; look it up or leave it out.
- **Set CPU and memory requests and a memory limit.** Setting the memory limit equal to the request is the safest default. Add a CPU limit only for a stated reason, because it throttles the process. Limits set for the whole Pod in `spec.resources` also count (stable since Kubernetes 1.38, beta since 1.34).
- **Use the newest stable API version that the target cluster serves.** Kubernetes no longer serves Ingress `networking.k8s.io/v1beta1` (since 1.22), CronJob `batch/v1beta1` and PodDisruptionBudget `policy/v1beta1` (since 1.25), or HorizontalPodAutoscaler `autoscaling/v2beta2` (since 1.26). Moving an Ingress to `v1` takes more than a new version string: `pathType` is required, and the backend fields are now `service.name` and `service.port`.

## Major — Hardening, only when it applies

- **Add network policies only when the task is hardening, or where the project already uses them.** When you add a default-deny policy, add the matching allow rules in the same change, including DNS if you deny egress. State that the policy does nothing unless the cluster's network plugin enforces it.
- **Add a disruption budget only when the task is hardening or availability, or where the project already uses them.** Prefer `maxUnavailable: 1`, which keeps working when the replica count changes. Never use `maxUnavailable: 0`, or a `minAvailable` equal to the replica count (such as `minAvailable: 1` with one replica), because node drains then never finish.
