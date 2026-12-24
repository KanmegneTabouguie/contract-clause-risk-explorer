# Stories - contract-clause-risk-explorer (#6)

- **Role BMAD :** Scrum Master / PO (backlog sharde)
- **Projet :** #6 · agent unique · Juridique / Contrats · Tree of Thoughts
- **Date :** 2026-12-13 · **Statut :** brouillon
- **Entrees :** [prd.fr.md](prd.fr.md) · [architecture.fr.md](architecture.fr.md) · [lld.md](lld.md) · **Version anglaise :** [stories.md](stories.md)

Groupe par epic (E0-E10). L'acceptation de chaque story est impliquee par le libelle AC, avec un lien
**Traces** vers une exigence PRD ou un ADR. `★` = **MVP-core** (PRD §4 : une clause -> signaux de risque
classes, cites, non-contraignants avec l'arbre explore, ou une abstention citee - deterministe, offline,
LLM scripte, sans cle). Il n'y a **pas de gate d'equivalence** (AD4) ; les garanties deterministes sont
structurelles.

## Vue des epics
| Epic | Theme |
|------|-------|
| E0 | Fondations & CI |
| E1 | Domaine : modeles + ancrage + grille + elagage/diversite + abstention (pur) |
| E2 | Orchestrateur ToT (boucle bornee) + determinisme offline LLM-scripte |
| E3 | Gates structurels : ancrage + schema + bornes + abstention + injection |
| E4 | Baseline single-pass equitable + harnais comparatif |
| E5 | `ExplorerLlmPort` LiteLLM (frontiere `<data>`, temp 0, identite de prompt) |
| E6 | Fixture CUAD + jeu golden ambigu (+ CUAD -> R2) |
| E7 | Langfuse + FinOps + audit |
| E8 | Evaluation deux-maisons |
| E9 | UI Streamlit + HumanReview |
| E10 | Experience profondeur>1 (gardee seulement si elle bat le fan-out) |

**MVP-core** (deterministe, offline, LLM scripte, sans cle, CI-vert ; prouve « zero risque non ancre /
absence bornee / bornes / abstention / detection CUAD » seul) : S0.1, S0.2, S1.1-S1.8, S2.1, S2.2, S2.3,
S2.4, S3.1, S3.2, S3.3, S4.1, S6.1, S6.2, S8.1.
**MVP-live** (vrai LLM branch/score, frontiere non-fiable, observabilite, UI, eval en ligne) : S0.3,
S4.2, S5.1, S5.2, S5.3, S6.3, S6.4, S7.1, S7.2, S7.3, S8.2, S9.1.
**Experience (post-MVP) :** E10 (S10.1-S10.2), construite seulement apres MVP-core + MVP-live verts,
uniquement pour produire le constat de profondeur ; elle **ne gate jamais le MVP**. **CUAD -> R2 (S6.4)
n'est construit que sur feu vert explicite.** Les epics **E7 (observabilite) et le FinOps restent
separes** de l'eval (competences distinctes).

## E0 - Fondations & CI
- ★ **S0.1** Scaffold (uv, hexagonal `domain/application/infrastructure`, ruff + mypy --strict + pytest vert). *Traces :* NFR11.
- ★ **S0.2** Gate CI (ruff + mypy + pytest, split offline/online ; un check securite comme #1/#2). *Traces :* NFR11.
- **S0.3** Config env (base/cle LiteLLM, Langfuse, plafond de tokens, bornes `W`/`D`, tier `tier-premium` ; secrets dans le coffre ; `.env.example`) ; aucun secret committe. *Traces :* AD9, AD13.

## E1 - Domaine (pur)
- ★ **S1.1** Contrats : `Clause`, `Span`, `CandidateReading`, `Branch`, `Risk`, `RiskReport`, `HumanReview` + enums (`RiskKind` span|absence, `Level` low|med|high, `Decision`) ; pydantic frozen, auto-validant. *Traces :* §5.
- ★ **S1.2** **Ancrage** (`domain/grounding.py`) : `is_exact_substring(span, clause)` (offsets verifies), recouvrement de span ; le controle d'ancrabilite par branche. Pur, teste. *Traces :* FR7, NFR2, AD3.
- ★ **S1.3** **Grille** (`domain/rubric.py`) : `level_to_int` (low/med/high -> 1/2/3), `score = produit` (1-9), ordre deterministe. Pur. *Traces :* FR4, AD7.
- ★ **S1.4** **Elagage + imposition de diversite** (`domain/prune.py`) : retirer les branches dominees, **quasi-doublons** (recouvrement spans citees + lecture - la garantie deterministe de diversite) et non ancrees ; style Specification. *Traces :* FR5, AD6.
- ★ **S1.5** **Abstention** (`domain/abstain.py`) : le declencheur **seuil-sur-le-plus-faible** (abstention ssi aucun risque survivant ne cite une sous-chaine valide) ; entree vide / non-clause -> abstention. Pur. *Traces :* FR8, NFR5, AD3.
- ★ **S1.6** **Metrique de diversite** (`domain/diversity.py`) : une mesure de diversite journalisee sur les branches survivantes (secondaire a la garantie dedup). *Traces :* FR3, AD6.
- ★ **S1.7** **Borne risque-absence** : au plus **1** par rapport, **note plafonnee** (ne depasse jamais un risque span ancre), etiquete « absence/non-verifie », valide seulement quand une **categorie CUAD attendue n'a aucune span correspondante** (via S1.8). *Depends on* S1.8. *Traces :* AD3, NFR1.
- ★ **S1.8** **Detection de presence de categorie** (`domain/categories.py`) : l'**enum des 41 categories CUAD** + un controle pur - la clause instancie-t-elle la categorie X (une span ancree y correspond) ? C'est l'**ancrage verifiable** dont dependent la borne risque-absence (S1.7) et le matching de categorie Piste-1 (S8.1). *Traces :* AD3, §9.

## E2 - Orchestrateur ToT + determinisme LLM-scripte
- ★ **S2.1** **Ports** : `ExplorerLlmPort` (`branch -> CandidateReading[]`, `score -> RatedReading`), `OrchestratorPort`, `ClockPort`, `TracePort`, `AuditPort`. *Traces :* §3 (hexagonal), AD1.
- ★ **S2.2** **`BoundedLoopOrchestrator`** (OrchestratorPort) : brancher -> noter+ancrer -> elaguer -> classer/abstenir, recursif jusqu'a la profondeur `D`, borne par `W` x `D`. *Traces :* FR3-9, AD1.
- ★ **S2.3** **`ExploreClause`** use-case : recevoir -> valider entree ancrable -> orchestrer (via `OrchestratorPort`) -> classer/abstenir -> `RiskReport` (+ audit). *Depends on* S2.2, S1.1-S1.8. *Traces :* FR1, FR9.
- ★ **S2.4** **`ExplorerLlmPort` scripte** (fakes) pour que branch/score soient deterministes offline. Les scenarios scriptes **couvrent chaque gate** : branches diverses, **quasi-doublons** (dedup), une branche **non ancree**, une clause **totalement non ancrable** (abstention), un risque **absence**, et une clause d'**injection** ; la machinerie se termine via chaque sortie sur des arbres fixes. *Traces :* AD8, S3.1-S3.3.

## E3 - Gates structurels
- ★ **S3.1** **Gate d'ancrage** : les spans citees de chaque risque `span` sont des sous-chaines exactes (offsets verifies) ; **risque non ancre = 0** ; la borne risque-absence (S1.7) tient. *Traces :* NFR1, NFR2.
- ★ **S3.2** **Gate schema + bornes** : un `RiskReport` type valide (ou abstention typee) ; `len(branches) <= W`, profondeur `<= D`, tokens `<= budget` ; depassement -> stop fail-safe. *Traces :* NFR3, NFR4, AD9.
- ★ **S3.3** **Gate abstention + injection** : abstention seuil-sur-le-plus-faible correcte ; une **clause d'injection** fabriquee ne peut pas changer le comportement, les bornes, les notes ou le disclaimer (cote code, scripte). *Traces :* NFR5, NFR6, AD5.

## E4 - Baseline single-pass equitable + harnais comparatif
- ★ **S4.1** **`SinglePassBaseline`** : une variante sans arbre avec la **meme grille + ancrage**, on demande la **lecture unique la plus risquee** (un fort best-effort, pas un epouvantail). *Traces :* FR10, AD4.
- **S4.2** **Harnais comparatif** : lancer ToT + baseline sur la meme clause ; le delta est mesurable (parite structurelle offline ; rappel-de-lecture-plus-risquee en ligne). *Traces :* NFR7.

## E5 - ExplorerLlmPort LiteLLM (live)
- **S5.1** **`LiteLLMExplorer`** (branch + score, temp 0, `complete` injectable) ; parse la sortie modele en `CandidateReading[]` / `RatedReading` ; les erreurs echouent en securite. *Traces :* AD13.
- **S5.2** **Frontiere `<data>` clause-non-fiable** : la clause n'atteint le modele **que dans la frontiere**, jamais comme instructions ; une injection ne peut pas changer le comportement, les bornes ou le disclaimer (test live). *Traces :* AD5, NFR6.
- **S5.3** **Registre de prompts** : les system prompts branch / score portent nom/version/hash ; l'identite est sur chaque generation. *Traces :* AD10.

## E6 - Fixture CUAD + jeu golden ambigu
- ★ **S6.1** **Acquisition CUAD + fixture** : un telechargement **ponctuel** de CUAD (CC BY 4.0, HuggingFace / Atticus), parser son JSON style SQuAD (texte de clause + categorie + span caractere), puis selectionner et committer un sous-ensemble de **~20-30 clauses etiquetees** sur ~8-10 categories a haut risque ; un loader. *Traces :* §9 (Piste 1), AD11.
- ★ **S6.2** **Enum des 41 categories CUAD (domaine) + mapping de categorie contraint** : l'enum vit dans `domain/categories.py` (S1.8) ; la **generation contrainte** vers lui est dans l'**adaptateur LiteLLM** (E5), `other` sinon ; seules les categories de l'enum notees en Piste 1. *Traces :* §9, AD11.
- **S6.3** **Jeu golden de clauses ambigues** (**>= ~30-50** clauses). **Sourcer le texte des clauses en externe** (CUAD / vrais contrats) et n'ecrire **que** la lecture alternative plus risquee + un critere enonce de « plus risque » - **ne pas auto-ecrire a la fois l'entree et la reponse** (l'eval serait circulaire). **Biais note :** le constat est **directionnel**, et les labels de lecture-plus-risquee devraient etre verifies independamment. Porte la these ToT. *Traces :* §9 (Piste 2), NFR7.
- **S6.4** **Jeu CUAD complet -> R2** (`contract-clause-risk-explorer/`, CC BY 4.0 attribue) ; runtime/CI n'ont besoin que du fixture committe. **Gated : construit seulement sur feu vert explicite.** *Traces :* AD11.

## E7 - Langfuse + FinOps + audit
- **S7.1** **Langfuse : un projet #6 dedie** ; le `TracePort` emet **des spans uniquement** (branch / score / prune), **pas de generations** (la gateway possede les generations donc chaque appel logge **une fois**) ; les runs d'eval non traces ; no-op par defaut. *Traces :* AD10, NFR10.
- **S7.2** **Store d'audit** : `record(RiskReport)` + `record_review(HumanReview)` lie au `report_id`, **fail-closed** (aucun rapport renvoye sans son enregistrement). Note : le texte de la clause peut etre sensible ; CUAD est public, un vrai usage redige (Presidio). *Traces :* §8.
- **S7.3** **FinOps** : branches x profondeur x tokens par run ; delta de cout **ToT vs baseline** ; doc `bench/` ; plafond dur LiteLLM `max_budget`. *Traces :* NFR8, AD9.

## E8 - Evaluation deux-maisons
- ★ **S8.1** **Gate golden Piste-1** (CI, modele scripte + fixture CUAD) : risque non ancre = 0 ; ancrage = 100% ; schema valide ; bornes ; abstention correcte ; un **cas golden d'injection** ; et **Recall@3 CUAD** (un risque touche une categorie experte ssi recouvrement de citation **>= 50%** et categorie correspond). *Depends on* S6.1, S6.2, S1.8. *Traces :* NFR1-6, §9.
- **S8.2** **Piste-2 en ligne** (qualite-modele, Langfuse) : **ToT vs la baseline equitable** sur le jeu golden ambigu - rappel de la lecture plus risquee, fidelite a la span citee, coherence inter-runs, diversite des branches ; humain + LLM-juge. **Directionnel a cette echelle** (lecon de #2). *Depends on* S6.3, S5.1, S4.1. *Traces :* NFR7, §9.

## E9 - UI Streamlit + HumanReview
- **S9.1** **Streamlit** : coller une clause -> l'**arbre explore** + les risques cites + le **disclaimer « pas un conseil juridique » non-contraignant** ; capture le **`HumanReview`** obligatoire (accept_flags / dismiss / escalate), persiste dans le store d'audit. *Traces :* FR11, §8.

## E10 - Experience profondeur>1 (post-MVP)
- **S10.1** **Profondeur>1 dans la meme boucle recursive bornee** : etendre une lecture survivante en sous-lectures, borne par `D` ; pas de changement de framework. *Traces :* AD2.
- **S10.2** **Mesurer profondeur>1 vs fan-out** sur le jeu golden ambigu (rappel de lecture plus risquee + FinOps) ; **gardee seulement si elle bat le fan-out**. Constat honnete dans les deux cas. *Traces :* AD2, NFR7, NFR8.

## Reutilisation depuis #2/#3/#4/#5 (copier-maintenant, extraire-au-troisieme-consommateur)
Le pattern d'adaptateur LiteLLM, le traceur no-op Langfuse + la discipline un-appel-une-fois, `ClockPort`,
la frontiere `<data>` non-fiable, le registre de prompts, le harnais d'eval-offline a port scripte, et la
forme d'eval deux-maisons sont reutilises en copiant maintenant ; une lib partagee n'est extraite qu'au
troisieme consommateur (regle de trois).

## Suite
Creer le repo `contract-clause-risk-explorer` (avec une description), construire le **MVP-core** jusqu'a
un gate offline vert (deterministe, LLM scripte, sans cle), puis le **MVP-live** (branch/score LiteLLM +
frontiere non-fiable + observabilite + UI + eval en ligne), puis l'**experience profondeur>1** (E10).
Memes livrables par projet que #1-#5 : blog bilingue + captures de preuve + diagramme system-design README
+ un post LinkedIn gitignore, plus la parite `docs/learning/`. LLD : [lld.md](lld.md).
