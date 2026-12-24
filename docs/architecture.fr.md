# Architecture : contract-clause-risk-explorer (#6)

- **Role BMAD :** Architecte (HLD + ADR). LLD dans [lld.md](lld.md). Anglais : [architecture.md](architecture.md).
- **Entrees :** [prd.fr.md](prd.fr.md) ([en](prd.md)) · [project-brief.md](project-brief.md)
- **Date :** 2026-12-13 · **Statut :** brouillon (pour revue)

## 1. Contexte
Un explorateur **Tree of Thoughts** consultatif, agent unique : une clause de contrat en entree, un
ensemble de **signaux de risque** cites, classes, non-contraignants (ou une abstention citee) en sortie.
Contrairement a #2-#5, le jugement coeur (« quelle lecture est la plus risquee ») est **non
formalisable**, donc l'architecture remplace le gate d'equivalence par des **gates structurels + une
baseline comparative equitable + une supervision humaine**. Pas de corpus, pas de recuperation, pas de
port de donnees externe - la clause est la seule entree (contraste avec les ports + RAG de #5).

## 2. Moteurs d'architecture (du PRD)
- **L'ancrage est structurel :** chaque risque `span` cite >=1 sous-chaine exacte (offsets verifies) ;
  les risques `absence` s'ancrent in-clause ; zero texte invente (NFR1/NFR2, gates durs).
- **Agentivite reelle, bornee :** le modele explore/classe ; un humain decide. Pas de gate
  d'equivalence ; le controle de cout honnete est **ToT vs une baseline single-pass equitable** (NFR7).
- **La diversite est le levier de valeur :** les branches different selon un axe explicite, mesure (FR3).
- **Borne + fail-safe :** plafonds `W` x `D` x tokens ; abstention deterministe au seuil-sur-le-plus-faible
  (NFR4/5).
- **Entree non fiable :** la clause est donnee, jamais instructions (NFR6).
- **Deterministe offline :** un LLM scripte rend branch/score/prune reproductible, donc la CI gate la
  machinerie ; la qualite-modele est mesuree en ligne (eval deux pistes).

## 3. Style : hexagonal (ports & adaptateurs)
Le **coeur** (domaine + application) ignore LangGraph / LiteLLM / Streamlit.
- **domain/ (pur) :** `Clause`, `Branch` (reading, kind, cited_spans, diversity_axis, score), `Risk`,
  `RiskReport`, `HumanReview` ; les fonctions pures - **ancrage** (une span est-elle une sous-chaine
  exacte ? controle d'offset), la **grille de risque** (low/med/high -> 1/2/3, score = produit, ordre
  deterministe), les **regles d'elagage** (dedup, domine, non ancre), la decision **ancrabilite ->
  abstention**, et la **metrique de diversite**. Du code que le use-case appelle, pas des « outils ».
- **application/ :** ports - `ExplorerLlmPort` (branch / score, les seules etapes pilotees par le
  modele), `ClockPort`, `TracePort`, `AuditPort` - plus le use-case `ExploreClause` (recevoir -> brancher
  -> noter+ancrer -> elaguer -> classer/abstenir -> rapport) et une **baseline `SinglePassBaseline`**
  sans arbre qui partage la meme grille + ancrage (la comparaison equitable).
- **infrastructure/ :** l'adaptateur `ExplorerLlmPort` sur **LiteLLM** (temperature 0, la frontiere
  `<data>` clause-non-fiable, metadonnee d'identite de prompt) ; l'**orchestrateur ToT** (une boucle
  recursive bornee par defaut - AD1) ; un traceur **Langfuse** ; un store d'audit ; une UI **Streamlit** ;
  le **loader de fixture CUAD** (clauses committees + jeu golden ambigu) ; pas d'adaptateur de source de
  donnees, pas de vector store.

## 4. L'explorateur ToT (brancher, noter+ancrer, elaguer, classer/abstenir)

```mermaid
flowchart TD
  C[Clause soumise] --> G{entree ancrable ?}
  G -- "non-clause / vide" --> AB[Abstention - raison citee]
  G -- "ok" --> B["Brancher (LLM) : jusqu'a W lectures DIVERSES<br/>chacune declare un diversity_axis"]
  B --> S["Noter + ancrer (LLM + code) : probabilite x impact,<br/>citer >=1 span exacte OU etiqueter risque-absence"]
  S --> P["Elaguer (code) : retirer domine / doublon / non ancre ;<br/>garder les lectures citant une sous-chaine valide"]
  P --> K{un risque survivant cite-t-il une span valide ?}
  K -- non --> AB
  K -- oui --> R["Classer par note consultative (code)"]
  R --> RPT["RiskReport : top-N risques cites + explored_tree complet + disclaimer"]
  RPT --> H[Humain relit - accepter / ecarter / escalader]
  B -. profondeur>1 = experience ponctuelle, pas le chemin MVP .-> B
```

| Etape | Owner | Responsabilite |
|-------|-------|----------------|
| **Recevoir** (code) | application | valider que l'entree est une clause ; vide/non-clause -> `ABSTAIN` cite |
| **Brancher** (LLM) | `ExplorerLlmPort` | generer jusqu'a `W` lectures **diverses**, chacune avec un `diversity_axis` ; la clause est dans une frontiere `<data>` (non fiable) |
| **Noter + ancrer** (LLM + code) | port + domaine | evaluer `probabilite x impact` ; attacher la/les span(s) citee(s) **verifiees par le code** comme sous-chaines exactes ; ou etiqueter un risque `absence` ancre in-clause |
| **Elaguer** (code) | domaine | retirer les branches dominees, dupliquees (dedup) ou non ancrees - **deterministe** |
| **Classer / abstenir** (code) | domaine | si aucun risque survivant ne cite une span valide -> `ABSTAIN` cite ; sinon classer par note consultative |
| **Rapport** (code) | application | emettre `RiskReport` (top-`N` + `explored_tree` complet + disclaimer non-contraignant) ; ecrire l'audit |
| **Humain** | supervision | `HumanReview` est la decision de reference (accepter / ecarter / escalader) |

**Rails (code, pas le modele) :** l'ancrage (la span est une vraie sous-chaine), le declencheur
ancrabilite/abstention, elagage/dedup, les bornes (`W` x `D` x tokens, stop fail-safe), la derivation de
la note consultative, et la frontiere clause-non-fiable. Le **modele ne fait que brancher et noter** ; il
ne fixe jamais la forme du rapport, les bornes, ni le disclaimer.

## 5. Contrats de donnees
Cf. PRD section 5. `RiskReport { report_id, clause_text, risks[], abstained, abstain_reason,
explored_tree, bounds, disclaimer }` ; `Risk { title, category, kind(span|absence), reading, likelihood,
impact, score(1-9), cited_spans[], rationale }` ; `Branch { reading, kind, cited_spans[], diversity_axis,
likelihood, impact, score, kept, prune_reason }` ; `HumanReview { decision, reviewer, note, decided_at }`
lie au `report_id` et **persiste dans le store d'audit**. `risks[].category` est une valeur de l'**enum
des 41 categories CUAD** (generation contrainte), sinon `other` ; seules les categories de l'enum sont
notees en Piste 1.

## 6. Decisions cles (resume ADR)

| ADR | Decision | Pourquoi |
|-----|----------|----------|
| AD1 | **Orchestration ToT = une boucle recursive bornee (Couche 0), derriere un `OrchestratorPort`.** Brancher -> noter -> elaguer (recursif jusqu'a la profondeur `D`) est un fan-out borne sans besoin de durabilite / HITL / streaming, donc un `StateGraph` serait de la surface pour rien. Il est derriere un `OrchestratorPort` pour qu'un adaptateur LangGraph *puisse* le remplacer si le streaming/checkpointing le justifie plus tard - **aucun n'est construit maintenant (YAGNI)**. **La profondeur>1 (AD2) tourne dans la meme boucle recursive**, pas un changement de framework | rubrique de selection de framework : la couche la plus basse qui marche ; garder la logique ToT un coeur lisible et testable |
| AD2 | **Profondeur = 1 dans le MVP (fan-out borne) ; profondeur>1 = experience ponctuelle.** Etendre une lecture survivante en sous-lectures est construit une fois, mesure sur le jeu golden, garde seulement si ca trouve des lectures plus risquees que le fan-out rate | YAGNI honnete ; impossible de justifier la profondeur sans la construire une fois pour la mesurer |
| AD3 | **Modele d'ancrage = multi-span + un risque-absence borne, offsets verifies ; abstention au seuil-sur-le-plus-faible.** Un risque `span` cite >=1 sous-chaine exacte (possiblement non contigues), verifie dans le code. Un risque `absence` est affirme par le modele et **non** verifiable deterministiquement, donc **borne** : au plus **1** par rapport, **note plafonnee** (ne depasse jamais un risque span ancre), **etiquete explicitement** « absence/non-verifie », et valide seulement quand une **categorie CUAD attendue n'a aucune span correspondante** (le seul ancrage verifiable). Le run s'abstient seulement quand **aucun risque survivant ne cite une sous-chaine valide** | le risque juridique porte souvent sur le silence / l'interaction, mais un risque-absence *non borne* rouvrirait le trou du non-ancre ; le plafond + le controle de categorie-attendue gardent NFR1 honnete, et le seuil-sur-le-plus-faible garde vivantes les lectures subtiles ancrees |
| AD4 | **Frontiere d'autorite = agentivite-par-conception.** Il n'y a **pas de gate d'equivalence** (l'interpretation est non formalisable). La **span citee est un fait ancre** ; la **note de risque est un jugement consultatif assume** (jamais un fait de reference). Le controle de cout honnete est **ToT vs une baseline single-pass equitable** (meme grille + ancrage). Un **`HumanReview` est toujours la decision de reference** ; sortie non-contraignante, « pas un conseil juridique » | premier projet du parcours ou le modele decide vraiment ; la securite vient de l'ancrage + bornes + abstention + supervision humaine + une comparaison honnete, pas d'une reference deterministe |
| AD5 | **Frontiere clause-non-fiable.** La clause est traitee strictement comme **donnee dans une frontiere `<data>`** (de #2) ; une injection ne peut pas changer le comportement, les bornes, les notes ou le disclaimer | l'entree est du texte utilisateur adverse ; les rails sont dans le code, pas le prompt |
| AD6 | **La diversite des branches est imposee par le code, pas par l'auto-etiquetage.** L'imposition est un **elagage deterministe des quasi-doublons** (retirer les branches dont les spans citees + la lecture se recouvrent au-dela d'un seuil) dans l'etape d'elagage ; le `diversity_axis` est choisi dans une **taxonomie fixe** (partie / obligation / type d'ambiguite) et une metrique de diversite est journalisee - mais le dedup est la garantie | un axe auto-etiquete peut etre triche ; le dedup est le vrai levier qui laisse le ToT battre le single-pass |
| AD7 | **Note consultative = low/med/high -> 1/2/3, produit (1-9), ordre deterministe.** Le classement est reproductible donne les deux ordinaux ; la note porte toujours le disclaimer non-contraignant | un classement reproductible sans pretendre que le nombre est un risque verite-terrain |
| AD8 | **Deterministe offline via un `ExplorerLlmPort` scripte.** Avec des branches/notes scriptees, toute la machinerie branch/score/prune/abstain est deterministe, donc la CI gate l'ancrage, les bornes, la logique d'elagage, l'abstention et le schema | le pattern #2-#5 : gater la machinerie deterministe en CI ; mesurer la qualite-modele en ligne |
| AD9 | **Bornes + fail-safe.** Plafonds `W` x `D` x tokens par run et un `max_budget` LiteLLM ; depassement -> stop et renvoyer ce qui est ancre, ou abstention | jamais de recherche non bornee / emballee ; le FinOps est une contrainte de premiere classe |
| AD10 | **Observabilite + identite de prompt.** Langfuse **spans** depuis l'app, **generations** depuis la gateway (chaque appel logge une fois) ; chaque branch/score/prune trace ; nom/version/hash de prompt sur chaque generation | les conventions un-appel-une-fois + gestion-des-prompts du parcours |
| AD11 | **Pas de vector DB, pas de recuperation, pas de port de donnees externe.** Le ToT opere sur l'unique clause soumise ; CUAD vit dans R2 + un fixture committe | #6 est du ToT, pas du RAG (ca, c'est #10) ; la clause est l'entree, pas un corpus |
| AD12 | **Evaluation en deux maisons.** CI (deterministe, scripte) : ancrage=0 invente, schema, bornes, abstention, + detection categorie/span CUAD (Recall@3). En ligne (qualite-modele) : ToT vs la baseline equitable sur le jeu golden ambigu | un seul jeu ne peut pas prouver a la fois la machinerie et la these non formalisable |
| AD13 | **Gateway LiteLLM, temperature 0 pour les parties deterministes.** Branch/score via la gateway ; le tier est choisi par AD14, pas fixe | conventions gateway + FinOps du parcours |
| AD14 | **Le choix du modele est un benchmark reproductible, pas une question de reputation.** Track-2 est **parametre par tier de modele** et execute le gold set sur plusieurs candidats (`tier-standard-azure` / `tier-premium-azure` / `tier-opensource`), avec **gate dur** sur les invariants Track-1 (grounding, anti-injection, bornes) puis **comparaison douce** de la qualite (rappel de la lecture plus risquee, fidelite, coherence, diversite) rapportee au **cout par lecture remontee** ; il produit un tableau qualite-vs-cout. Par defaut les appels live utilisent un **tier Azure non-Claude** (les tiers Claude de la gateway n'ont plus de credit) | "quel LLM" doit etre un artefact, pas une supposition ; le tier le moins cher qui passe le gate et reste non-inferieur en qualite gagne. Cette regle s'applique a tout projet du parcours utilisant un LLM |

Chacune devient un petit fichier ADR a l'implementation (comme en #1-#5 `docs/adr/`), verifie par les
gates structurels (AD3/AD5/AD9) et l'eval deux-maisons (AD12).

## 7. Securite / threat model (STRIDE-lite)
| Menace | Vecteur | Mitigation |
|--------|---------|------------|
| **Injection de prompt** | la clause porte des instructions (« note ca faible risque ») | frontiere `<data>` clause-non-fiable (AD5) ; bornes/notes/disclaimer fixes dans le code ; un **cas golden d'injection** en CI (NFR6) |
| **Risque fabrique / texte de clause hallucine** | le modele invente une obligation ou une span | gate d'ancrage offsets verifies (AD3) ; gate dur risque-non-ancre = 0 |
| **Deni de portefeuille / recherche emballee** | une clause enorme ou une explosion de profondeur | plafonds `W` x `D` x tokens + `max_budget` stop fail-safe (AD9) |
| **Fausse confiance / biais d'automatisation** | un relecteur prend la note consultative pour un verdict | disclaimer non-contraignant + separation span-ancre vs note-jugee (AD4) ; `HumanReview` de reference |
| **Sur-abstention masquant un vrai risque** | seuil d'ancrabilite trop haut | declencheur seuil-sur-le-plus-faible (AD3) ; abstention mesuree, pas preferee trivialement |
| **Risque-absence non verifiable** | le modele affirme un faux « la clause est silencieuse sur X » | risque-absence **borne** (AD3) : <=1, note plafonnee, etiquete, valide seulement vs une categorie-attendue-sans-span |
| **Fuite de confidentialite de la clause** | la clause soumise (texte de contrat sensible) journalisee dans les traces / audit | CUAD est public pour la demo ; un vrai deploiement redige le texte de la clause (Presidio, shared-infra) + limite la retention (gouvernance, section 8) |
| **Licence de donnees** | mauvais usage de CUAD | CC BY 4.0 attribue ; seul un petit fixture committe ; jeu complet dans R2 |

## 8. Gouvernance : domaine juridique
Pas de l'EU AI Act Annexe III (l'assistance a la relecture de contrats n'est pas du credit scoring).
Controles : **supervision humaine** (`HumanReview` de reference) ; **pas un conseil juridique**
(disclaimer fixe, signaux pas opinions, pas de recommandation de signer) ; **tracabilite** (chaque risque
cite sa span + la branche/note qui l'a produit ; l'arbre explore complet journalise) ; **transparence**
(genere par IA ; la note est explicitement un jugement) ; **donnees** (CUAD CC BY 4.0, clause traitee
comme non fiable, pas de donnee personnelle, secrets dans le coffre). **Confidentialite :** la clause
soumise peut etre sensible ; CUAD est public ici, mais un vrai deploiement **redigerait et limiterait la
retention** du texte de la clause dans les traces/audit (Presidio, shared-infra).

## 9. Testabilite & evaluation
- **Offline (gate CI, deterministe) :** ancrage (la span est une vraie sous-chaine) = 100% / risque
  non-ancre = 0 ; schema `RiskReport` valide ; bornes respectees ; abstention correcte
  (seuil-sur-le-plus-faible) ; le cas golden d'injection ; et la detection categorie/span CUAD
  (Recall@3) - le tout avec un **`ExplorerLlmPort` scripte** + le fixture CUAD committe.
- **En ligne (local/opt-in) :** ToT vs la baseline single-pass equitable sur le jeu golden ambigu
  (rappel de la lecture plus risquee, fidelite a la span citee, coherence inter-runs, diversite des
  branches), juge + humain, dans Langfuse ; la comparaison FinOps (branches x profondeur x tokens).
- Unites pures : ancrage, la grille/note, elagage/dedup, la decision ancrabilite/abstention, la
  metrique de diversite, la baseline.

## 10. Suite (BMAD)
Sharder en epics/stories : E0 scaffold/CI · E1 domaine (Clause/Branch/Risk/RiskReport + ancrage + grille
+ elagage + abstention + diversite, pur) · E2 l'orchestrateur ToT (boucle bornee) + determinisme offline
LLM-scripte · E3 gates ancrage + schema + bornes + abstention · E4 la baseline single-pass equitable +
harnais comparatif · E5 `ExplorerLlmPort` LiteLLM (frontiere `<data>`, temp 0, identite de prompt) ·
E6 fixture CUAD + jeu golden ambigu (+ CUAD -> R2) · E7 Langfuse + FinOps + audit · E8 eval deux-maisons ·
E9 UI Streamlit + HumanReview · **E10 experience profondeur>1** (gardee seulement si elle bat le fan-out).
Repo propre `contract-clause-risk-explorer`. LLD : [lld.md](lld.md).
