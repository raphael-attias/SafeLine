# M1 — Fix MGT_PG : preuve (100% local)

## Bug
compose.yaml pose MGT_PG, mais le binaire mgt ne lisait que DATABASE_URL ->
MGT_PG ignoré -> défaut durcodé postgres://safeline-ce:safeline-ce@127.0.0.1/safeline-ce
(db.go:18) -> en prod (DB=safeline-pg) : connection refused :5432 -> crash en boucle.

## Fix (commit 47cd5fc)
db.go : MGT_PG env-first (prime DATABASE_URL), fail-fast si DSN vide.
Bonus : correctif go.mod parser Go 1.27 (commentaire /* */ -> //) dans build-local-pure.sh.

## Preuve build
- Binaire amd64 : strings | grep -c MGT_PG = 2  (avant : 0)
- Binaire arm64 : strings | grep -c MGT_PG = 2  (avant : 0)
- 2 images rebuildées : safeline-mgt:local-pure (amd64/linux) + :local-pure-arm64 (arm64/linux)

## Preuve runtime (test contrasté, arm64 natif)
(A) MGT_PG=postgres://safeline-ce:safeline-ce@pg-probe/... (hôte != 127.0.0.1)
    -> "Init database" + "Init models" PASS, zero "refused"/"127.0.0.1",
       jusqu'à "Staring..." (gRPC :9002 + HTTP :1443 en écoute). => MGT_PG HONORÉ.
(B) MGT_PG=...@10.255.255.1 (mort)
    -> s'arrête à "Init database" (GORM async, non-fatal) => lit bien MGT_PG, pas le défaut.

## Limite connue (indépendante de M1)
FSL "degraded, offline" : le stub FVM (libfvm.a de .build-local/fvm/stub.c) ne produit
pas de bytecode de règles réel -> la détection yanshi est en mode dégradé.
=> impacte M4 (blocage SQLi) : à valider/annoncer.
