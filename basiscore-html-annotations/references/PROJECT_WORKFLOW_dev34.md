# Owner-approved JSON-LD policy — v0.3.0-dev.34

Read with AGENTS.md before dev.33, dev.32, dev.31 and dev.30. This overlay supersedes earlier JSON-LD restrictions. The plan extension remains `dev32`; every Single page now requires explicit `seo.role` after reviewing the actual content, layout, navigation and purpose. The agent makes the semantic classification, not the user. Do not classify by filename alone. Reanalyze old plans to add the role. Allowed values: `home`, `about`, `contact`, `other`. List/Show have no role property.

| Page | JSON-LD identity (usedforid) |
|---|---|
| Single / about | `[##cms.cms.ownerid##]` |
| Single / contact | `[##cms.cms.ownerid##]` |
| Show (any confirmed request) | `[##cms.query.id##]` |
| Single / home or other; List | No new owner-approved JSON-LD source; preserve existing unrelated metadata |

Before DOCTYPE, for About and Contact (example LID 1):

```html
<basis core="dbsource" source="basiscore" name="bcjson" lid="1" usedforid="[##cms.cms.ownerid##]">
  <member request="json-ld" type="scalar" name="json" />
</basis>
```

In head:

```html
<script type="application/ld+json">
[##bcjson.json.Column1##]
</script>
```

For Show use the same structure with `usedforid="[##cms.query.id##]"`. Use actual page LID in all cases. `bcjson` is the generator's deterministic alias; the owner's example uses `json`, which resolves to the same scalar field under that name. No manual company or object ID, extra requirements entry, invented Schema.org type, or static JSON payload. The `jsonLd` boolean is derived by the engine; conflicting opt-outs or explicit manual JSON-LD IDs block conversion. An existing exact equivalent producer/consumer can be migrated and deduplicated. Existing unrelated JSON-LD on a managed page needs explicit `replaceJsonLd:true` review before replacement; conflicting sources or nested/shared JSON-LD need explicit migration. On unmanaged pages preserve existing JSON-LD; do not generate a new one without owner evidence.

Example plan metadata (semantic roles, filenames arbitrary):

```json
{"kind":"single","role":"about","lid":1}
{"kind":"single","role":"contact","lid":2}
{"kind":"single","role":"home","lid":1}
{"kind":"show","lid":1,"request":"product"}
```

Engine applies and verifies the source identity, LID, one page-local producer and one head binding, no duplicate JSON-LD in reachable INCs on managed pages. The conversion report records role and identity; strict `verify` independently rechecks source and head against that report even if the manifest was regenerated. Use the same reviewed plan and answers across agents. Semantic interpretation may differ before review; no live BasisCore test or independent third-party agent certification is claimed. Open Graph, canonical, Title/Description, forms, CALL and asset rules are unchanged. Native paging and comments are now implemented in the dev.35 overlay. Independent Twitter Cards remain pending.
