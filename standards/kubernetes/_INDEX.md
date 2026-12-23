<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# kubernetes Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **kubernetes** | `**/Chart.yaml`, `**/kustomization.yaml`, `**/kustomization.yml` | kubernetes, k8s, kubectl, kustomize, helm chart, networkpolicy, poddisruptionbudget, readinessprobe, livenessprobe, securitycontext |
| kubernetes → helm-kustomize ref | `**/Chart.yaml`, `**/kustomization.yaml`, `**/kustomization.yml`, `**/values*.yaml`, `**/templates/**` | helm, kustomize, kustomization |

> Load `<SKILLS>/kubernetes/SKILL.md` for manifests, Kustomize files and Helm charts. A plain manifest has no telling file name, so `cook_route.touches_kubernetes` reads touched `.yaml` and `.yml` files: `apiVersion:` and `kind:` at the start of a line, in one document, minus other tools' configs (Backstage, Skaffold, eksctl, kind, kubelet, kubeconfig).
> Load `<SKILLS>/kubernetes/refs/helm-kustomize.md` for a Helm chart or a Kustomize file.
