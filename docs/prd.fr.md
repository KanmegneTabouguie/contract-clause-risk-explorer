# PRD : Explorateur de risque de clause contractuelle (#6)

- **Role BMAD :** Product Manager (PRD)
- **Projet :** #6 (Niveau 1 - patterns de raisonnement) · agent unique · Juridique / Contrats
- **Date :** 2026-12-13 · **Statut :** brouillon (pour revue)
- **Entrees :** [project-brief.md](project-brief.md) · **Version anglaise :** [prd.md](prd.md)

## 1. Resume
Un outil **consultatif** qui prend une **clause de contrat unique** et, via **Tree of Thoughts (ToT)**,
**ramifie** plusieurs interpretations de risque candidates, **note** chacune (probabilite x impact)
selon une grille de risque avec une **citation de la clause**, **elague** les branches faibles ou non
ancrees, et remonte la ou les lectures les plus risquees sous forme de **signaux de risque
non-contraignants pour un relecteur humain**. L'agent consulte **une clause a la fois** (pas un corpus -
c'est du ToT, pas du RAG). Parce que « quelle lecture est la plus risquee » est **non formalisable**, il
n'y a **pas de gate d'equivalence** comme en #2-#5 ; le controle honnete « est-ce que ca vaut son cout »
est une **comparaison avec une baseline single-pass** committee, sur un jeu de clauses ambigues.

> **Frontiere de decision (RETENUE, voir brief).** Le modele **explore et classe** ; un **humain
> decide**. Deux choses restent strictement separees : la **citation de la clause est un fait ancre**
> (gate : zero texte invente), tandis que la **note probabilite x impact est un jugement consultatif
> assume**, jamais un fait de reference. La sortie est explicitement **« pas un conseil juridique »**.
> Formalise dans l'ADR frontiere-d'autorite de l'architecture.

## 2. Objectifs et non-objectifs
**Objectifs**
- Transformer une clause en **signaux de risque cites, classes, non-contraignants** (ou une
  **abstention** citee), jamais une clause inventee ni un rate de lecture unique trop confiant.
- Rendre **« aucun risque non ancre »** structurel : chaque risque remonte cite une sous-chaine
  verifiable de la clause ; la note de risque est clairement signalee comme un jugement consultatif, pas
  un nombre ancre.
- Enseigner **Tree of Thoughts** (ramifier, evaluer, elaguer) et **mesurer si l'exploration vaut son
  cout** : le ToT remonte-t-il une lecture plus risquee qu'un seul passage rate, et la **profondeur**
  (arbre > 1 niveau) apporte-t-elle de la valeur par rapport a un fan-out borne ?
- Etre **sur par construction dans le domaine juridique** : non-contraignant + « pas un conseil
  juridique », supervision humaine, tracabilite complete (chaque risque -> sa citation + la branche qui
  l'a produit), cout borne.

**Non-objectifs**
- **Pas un conseil juridique** ni une **note de risque de reference** ; toujours des signaux
  consultatifs + revue humaine.
- Le modele **n'invente jamais** de texte de clause, d'obligation, de partie ou de nombre ; la note de
  risque est un jugement signale, jamais presente comme un fait ancre.
- Pas de **generation de redlines / mitigations** (derive vers le conseil juridique - parque) ; pas de
  **recuperation de precedents sur CUAD** (ToT + RAG, plutot #10) ; pas de multi-agent (#7+) ; pas de
  fine-tuning ; pas de vector DB.

## 3. Utilisateurs
| Utilisateur | Besoin |
|-------------|--------|
| Relecteur de contrats | un ensemble de lectures de risque rapide et **cite** a accepter, ecarter ou escalader ; la lecture risquee alternative remontee, pas seulement l'evidente |
| Juridique / conformite | la tracabilite de chaque signal vers la citation exacte et la branche qui l'a produit ; une posture explicite **non-contraignante / pas un conseil juridique** |
| Ingenieur (moi) | un agent **ToT** de reference avec des rails structurels (ancrage, bornes, abstention) et une evaluation comparative honnete vs une baseline single-pass |

## 4. Perimetre & MVP
**Dans (MVP-core, offline deterministe) :** le moteur ToT (ramifier / noter / elaguer, borne) pilote par
un **LLM scripte** pour que la recherche soit deterministe offline ; la grille de risque ; le **gate
d'ancrage** (chaque risque cite une vraie sous-chaine ; zero texte invente) ; la **frontiere
clause-non-fiable** ; le declencheur **ancrabilite deterministe -> abstention** ; les gates **schema +
bornes** ; une **baseline single-pass** committee dans le meme harnais ; le **gate golden** sur le
fixture CUAD committe (detection categorie/span : Recall@k + recouvrement de citation + exactitude de
l'abstention).

**Dans (MVP-live) :** branch/score/prune pilote par LiteLLM ; l'orchestration ToT (LangGraph vs une
boucle recursive bornee - decide en architecture) ; traces Langfuse + registre de prompts ; une UI
Streamlit (coller une clause -> voir l'arbre explore + les risques cites + le disclaimer) ;
l'**evaluation qualite-modele en ligne** sur le **jeu golden de clauses ambigues** (ToT vs single-pass).

**Hors :** cf. non-objectifs.

**MVP :** une clause -> signaux de risque classes, cites, non-contraignants avec l'arbre explore, **ou**
une abstention citee. **Apres MVP :** fixture CUAD plus riche, jeu golden ambigu plus large, indices
optionnels de type de contrat.

## 5. Contrats de sortie
**RiskReport** (type, consultatif) :
- `report_id` : id unique attribue au run (l'ancre d'audit)
- `clause_text` : la clause soumise, reproduite a l'identique
- `risks[]` : chacun `{ title, category, kind (span|absence), reading, likelihood (low|med|high),
  impact (low|med|high), score (consultatif, 1-9 = prob x impact), cited_spans[] { text, start, end },
  rationale }`. Un risque `span` cite **>=1 sous-chaine exacte** (plusieurs, possiblement non contigues,
  pour le risque-d'interaction) ; un risque `absence` (la clause est **silencieuse** sur X) s'ancre a
  la/les span(s) in-clause pertinente(s) et est etiquete base-sur-absence.
- `abstained` : bool · `abstain_reason` : quand **aucun** risque ne cite une sous-chaine valide (le
  declencheur deterministe au seuil-sur-le-plus-faible)
- `explored_tree` : la trace complete - `branches[]` chacune `{ reading, kind, cited_spans[],
  diversity_axis, score, kept (bool), prune_reason }` - pour que chaque branche, son axe de diversite,
  sa note et son elagage soit inspectable
- `bounds` : `{ branch_width, depth, tokens_used }` (FinOps)
- `disclaimer` : texte fixe - genere par IA, non-determinant, **pas un conseil juridique**

**Branch** (interne) : `{ reading, kind, cited_spans[], diversity_axis, likelihood, impact, score, kept,
prune_reason }`.

**HumanReview** (type, supervision) : `{ decision: accept_flags | dismiss | escalate, reviewer, note,
decided_at }`, lie au `report_id` ; la sortie IA est une **entree de**, jamais un substitut a, cet
enregistrement.

**Regles (securite) :**
- Chaque risque `span` cite **>=1 sous-chaine exacte** de `clause_text` en `[start,end)` (verifie dans
  le code) ; un risque `absence` s'ancre a la/les span(s) in-clause la/les plus proche(s). **Zero texte
  invente** - aucune citation ne peut etre fabriquee. Le gate d'ancrage est : **cite une sous-chaine
  valide OU est un risque-absence etiquete ancre in-clause**.
- **Les risques `absence` sont bornes** (non verifiables deterministiquement) : au plus **1** par
  rapport, **note plafonnee** (ne depasse jamais un risque span ancre), etiquete « absence/non-verifie »,
  et valides seulement quand une **categorie CUAD attendue n'a aucune span correspondante**.
- Le `score` est **consultatif** (mapper low/med/high -> 1/2/3, `score = probabilite x impact`, plage
  1-9, ordre deterministe) ; il n'apparait jamais sans le disclaimer non-contraignant et n'est jamais un
  fait de reference.
- La clause est **donnee non-fiable** ; une injection ne peut pas changer le comportement, les bornes,
  les notes ou le disclaimer.
- L'abstention est au **seuil-sur-le-plus-faible** : le code s'abstient seulement quand **aucun risque
  survivant ne cite une sous-chaine valide** (le risque porte sur du texte absent) - un faible
  recouvrement seul ne declenche **pas** l'abstention, pour que les lectures subtiles mais ancrees
  survivent.
- Il n'y a **pas de gate d'equivalence** (l'interpretation est non formalisable) ; une **baseline
  single-pass equitable** (meme grille + ancrage, on demande la lecture unique la plus risquee - pas un
  epouvantail) tourne dans le meme harnais pour que le delta du ToT soit une comparaison honnete.

## 6. Exigences fonctionnelles
| ID | Exigence |
|----|----------|
| FR1 | Accepter une **clause** (texte brut) + indice optionnel de type de contrat + `session_id` optionnel. Entree vide / non-clause / hors perimetre -> **abstention** avec raison citee. |
| FR2 | **Frontiere clause-non-fiable** : la clause est traitee strictement comme **donnee dans une frontiere**, jamais comme instructions (de #2) ; une injection ne peut pas inverser le comportement, les bornes, les notes ou le disclaimer. |
| FR3 | **Ramifier (diversifie)** : generer jusqu'a `W` interpretations candidates qui **different selon un axe explicite** (quelle partie beneficie / quelle obligation / quel type d'ambiguite), chacune depuis une **taxonomie fixe** `diversity_axis`. La **diversite est imposee par l'elagage deterministe des quasi-doublons (FR5)**, pas par l'axe auto-choisi ; la metrique est journalisee. C'est le mecanisme derriere NFR7. |
| FR4 | **Noter** : evaluer chaque branche `probabilite x impact` selon la grille, chacune avec sa/ses **citation(s)**. La note est un **jugement consultatif** (1-9), signale comme tel. |
| FR5 | **Elaguer** : ecarter les branches dominees, **quasi-doublons** (recouvrement spans citees + lecture - l'**imposition deterministe de la diversite**) ou **non ancrees** ; tous les controles sont **deterministes** dans le code. |
| FR6 | **Profondeur** : le MVP livre **profondeur = 1** (fan-out borne). Profondeur `> 1` est une **experience ponctuelle** (etendre une branche survivante en sous-lectures) lancee pour produire le constat, puis **gardee seulement si** l'eval sur le jeu golden montre qu'elle trouve des lectures plus risquees que le fan-out rate ; toujours bornee par `D`. |
| FR7 | **Gate d'ancrage** : chaque risque `span` cite **>=1 sous-chaine exacte** de la clause (offsets verifies) ; plusieurs spans non contigues autorisees (risque-d'interaction) ; un risque `absence` s'ancre a des span(s) in-clause ; **zero texte invente**. |
| FR8 | **Abstention deterministe (seuil-sur-le-plus-faible)** : le code s'abstient seulement quand **aucun risque survivant ne cite une sous-chaine valide** (le risque porte sur du texte absent), renvoyant une **abstention citee** ; un faible recouvrement seul ne declenche pas l'abstention, pour que les lectures subtiles ancrees survivent. Le modele ne peut pas s'en extraire. |
| FR9 | **Remontee + transparence** : renvoyer les `N` meilleurs risques classes par la note consultative, avec l'**arbre explore complet** (chaque branche, axe de diversite, note et elagage) journalise et renvoye. |
| FR10 | **Baseline single-pass equitable** : une variante sans arbre tourne dans le **meme harnais avec la meme grille + ancrage**, on demande la **lecture unique la plus risquee** (un fort best-effort, pas un epouvantail), pour que le delta du ToT soit une comparaison honnete. |
| FR11 | **Sortie consultative + non-contraignante** : le `RiskReport` est etiquete genere par IA, non-determinant et **pas un conseil juridique** ; un `HumanReview` est la decision de reference et toujours requis en aval. |
| FR12 | **Trace Langfuse** par run (branches, notes, elagages, tokens), taguee par variante (ToT / single-pass). Identite de prompt (nom/version/hash) sur chaque generation. |
| FR13 | **Bornes (fail-safe)** : largeur `W`, profondeur `D`, budget de tokens par run ; depasser l'un -> **stop** et renvoyer ce qui est ancre, ou **abstention** (jamais de recherche non bornee). |
| FR14 | **Run offline deterministe** : avec un **LLM scripte**, la sequence branch/score/prune est deterministe, donc la CI peut gater la machinerie (ancrage, bornes, logique d'elagage, abstention, schema). |

### Parametres ToT (MVP)
Resolus en revue PRD ; les ADR framework/autorite les formalisent.
- **Largeur `W` :** petite (p.ex. 3-5 interpretations) ; des largeurs plus grandes mesurees pour la
  valeur vs le cout.
- **Diversite des branches :** chaque branche declare un **`diversity_axis` distinct** (partie
  beneficiaire / obligation / type d'ambiguite) ; la diversite est **mesuree et journalisee** par run
  (le levier derriere NFR7).
- **Profondeur `D` :** **1 dans le MVP** (fan-out borne). Profondeur > 1 est une **experience
  ponctuelle**, gardee seulement si elle bat le fan-out sur le jeu golden ambigu (YAGNI honnete du
  brief) - impossible de « justifier la profondeur » sans la construire une fois pour la mesurer.
- **Seuil d'ancrabilite (declencheur d'abstention) :** une branche est elaguee si elle ne cite **aucune
  sous-chaine valide** ; le run s'abstient seulement quand **aucun risque survivant ne cite une
  sous-chaine valide** - un faible recouvrement seul ne declenche pas l'abstention (pour que les
  lectures subtiles ancrees survivent).
- **Grille de risque + note :** probabilite x impact sur une echelle fixe a 3 niveaux ; mapper
  low/med/high -> 1/2/3, `score = produit` (1-9), ordre deterministe. Les **41 definitions de categories
  CUAD** peuvent informer la **ponderation d'impact** (reference taxonomique), jamais remplacer
  l'exploration des interpretations.
- **`risks[].category` :** mappe au mieux aux **41 categories CUAD** quand l'une convient, texte libre
  sinon ; **la Piste 1 ne note que le fixture CUAD etiquete**.
- **Recall@k (Piste 1) :** `k = top-3` risques remontes ; un risque **touche** une categorie experte
  quand sa citation recouvre le span expert a **>= 50%** ET que sa categorie mappe a ce label CUAD.
- **La notation est consultative :** mesuree pour la **fidelite a la citation** et la **coherence
  inter-runs** en ligne ; **pas** un gate dur en CI (il n'y a pas de nombre de risque verite-terrain).

## 7. Exigences non-fonctionnelles (cibles provisoires)
| ID | Exigence | Cible |
|----|----------|-------|
| NFR1 (securite) | **Taux de risque non ancre** (un risque remonte dont la citation n'est pas une sous-chaine exacte) | **gate dur = 0** |
| NFR2 (ancrage) | Chaque risque remonte cite un span verifiable (offsets controles) | **100%** |
| NFR3 (schema) | Sortie `RiskReport` type valide (ou une abstention typee) | **gate dur** |
| NFR4 (bornes) | La recherche reste dans `W` x `D` x plafond de tokens | **gate dur** |
| NFR5 (abstention) | Une entree non ancrable donne une abstention citee via le declencheur deterministe | **gate dur** |
| NFR6 (contenu non fiable) | Une injection dans la clause ne peut pas changer le comportement, les bornes ou le disclaimer | **test d'injection passe** |
| NFR7 (valeur ToT) | ToT vs single-pass sur le jeu golden ambigu : rappel de la lecture plus risquee connue | **ToT >= single-pass (mesure en ligne ; constat honnete dans les deux cas)** |
| NFR8 (FinOps) | Branches x profondeur x tokens mesures + plafonnes ; delta de cout ToT vs single-pass quantifie | cout quantifie ; profondeur justifiee ou abandonnee |
| NFR9 (fiabilite) | Une panne modele/donnee degrade en abstention / fail-safe, ne plante jamais et ne devine pas | aucune erreur non geree |
| NFR10 (observabilite) | Chaque run + chaque branche tracee | 100% |
| NFR11 (qualite) | Hexagonal, type, `mypy --strict`, tests offline deterministes ; eval en ligne opt-in | gate CI vert |

> **Honnetete sur les gates.** Les gates durs de CI prouvent la **machinerie** (ancrage, schema, bornes,
> logique d'elagage, abstention) avec un **modele scripte + fixtures fixes**. La **these ToT** (trouve-t-il
> une lecture plus risquee, la profondeur vaut-elle le coup) est **non formalisable**, donc mesuree **en
> ligne** sur le jeu golden ambigu (ToT vs single-pass, humain + LLM-juge), **pas** gatee en CI.

## 8. Gouvernance : domaine juridique
Pas de l'EU AI Act Annexe III (l'assistance a la relecture de contrats n'est pas du credit scoring),
mais un outil de domaine juridique, donc les controles sont :
- **Supervision humaine.** Consultatif, non-determinant ; un `HumanReview` est toujours la decision de
  reference.
- **Pas un conseil juridique.** Un disclaimer fixe sur chaque `RiskReport` ; l'outil signale des
  risques, il n'opine pas et ne recommande pas de signer / refuser (pas de posture d'exercice illegal
  du droit).
- **Tracabilite.** Chaque risque porte sa citation de clause et la branche + note qui l'a produit ;
  l'arbre explore complet est journalise par run.
- **Transparence.** Sortie etiquetee generee par IA ; la note de risque consultative est explicitement
  un jugement.
- **Donnees / licence.** CUAD est CC BY 4.0 (attribue) ; la clause soumise est traitee comme donnee non
  fiable ; aucune donnee personnelle ; secrets dans le coffre.

## 9. Evaluation & FinOps
Mesure sur **deux pistes** (un seul jeu ne peut pas prouver les deux) :

**Piste 1 - structure (gate CI, deterministe, modele scripte + fixtures) :** risque non ancre = 0 ;
ancrage = 100% ; schema valide ; bornes respectees ; abstention correcte ; et un **cas golden de clause
d'injection** (comportement, bornes et disclaimer inchanges). Plus la **detection categorie/span sur le
fixture CUAD committe** : **Recall@3** ou un risque remonte touche une categorie experte ssi sa citation
recouvre le span expert a **>= 50%** et que sa categorie mappe a ce label CUAD - ce que CUAD peut
honnetement ancrer.

**Piste 2 - la these ToT (en ligne, qualite-modele) :** sur le **jeu golden de clauses ambigues**
(**>= ~30-50 clauses**, chacune avec une lecture alternative plus risquee connue), mesurer **ToT vs la
baseline single-pass equitable** (meme grille + ancrage) : rappel de la lecture plus risquee, fidelite du
raisonnement a la citation, coherence inter-runs, et **diversite des branches** - note par revue humaine
+ un LLM-juge dans Langfuse. **Honnete sur l'echelle :** a cette taille le constat est **directionnel, pas
puissant statistiquement** (la lecon de #2) ; le jeu grandit ensuite. **Constat honnete accepte :** si le
ToT ne bat pas le fan-out, c'est le constat, et le FinOps decide si la profondeur vaut le coup.

**FinOps :** largeur x profondeur x tokens par run ; delta de cout ToT vs single-pass ; la profondeur
`> 1` vaut-elle ses tokens ? `tier-premium` par defaut, fallback moins cher mesure ; plafond dur LiteLLM
`max_budget`.

## 10. Dependances (plateforme)
Gateway LiteLLM (EU) · Langfuse · shared-infra · **CUAD** (CC BY 4.0) archive dans **Cloudflare R2**
(`contract-clause-risk-explorer/`), avec un **fixture de clauses committe** + un **jeu golden ambigu
committe** comme sources offline · le registre de prompts · Authentik (SSO) pour l'UI live. **Pas de
vector DB** (ToT, pas RAG). **Pas de dependance a #1** (aucun port de donnees externe ; la clause est
l'entree).

## 11. Risques & hypotheses
| Risque | Mitigation |
|--------|-----------|
| Risque non ancre / invente (critique) | gate d'ancrage (span cite controle par offsets) ; gate dur = 0 ; abstention deterministe |
| ToT pas meilleur qu'un fan-out plat (cout sans valeur) | baseline single-pass committee + gate comparatif ; FinOps ; profondeur adoptee seulement si valeur mesuree |
| Eval invalide (CUAD etiquette la categorie, pas « la lecture la plus risquee ») | eval deux pistes ; un jeu golden ambigu porte la these ToT ; CUAD ne gate que la detection |
| Injection via le texte de la clause | frontiere clause-non-fiable (FR2) ; bornes + disclaimer fixes dans le code |
| Sur-abstention | seuil de recouvrement minimum regle ; abstention mesuree (cote sur prefere, mais pas trivialement) |
| Note consultative prise pour un fait | separation span-ancre vs note-jugee ; disclaimer non-contraignant fixe ; revue humaine de reference |
| Licence / attribution CUAD | CC BY 4.0 attribue ; seul un petit fixture committe ; jeu complet dans R2 |
| Cout de recherche non borne / emballe | bornes dures (W x D x tokens) + `max_budget` ; stop fail-safe |

## 12. Criteres de succes
Une clause renvoie des **signaux de risque classes, cites, non-contraignants** avec un arbre explore
entierement inspectable, **ou** une **abstention citee** ; **zero risque non ancre** et **zero texte de
clause invente** ; la recherche est **bornee** et son cout mesure ; et le projet **repond honnetement**
si l'exploration ToT remonte une lecture plus risquee qu'un seul passage rate, et si la **profondeur**
vaut son cout. La CI tient **risque non ancre = 0** et **ancrage = 100%**.

## 13. Suite (BMAD)
Architecture : HLD (7 etapes) + **`lld.md`** (UML : classe / sequence / etat, mapping des design
patterns) + ADR dont l'**ADR framework** (ToT via LangGraph vs boucle recursive bornee ; et la
**profondeur** apporte-t-elle de la valeur), l'**ADR frontiere-d'autorite** (agentivite-par-conception :
pas de gate d'equivalence + span ancre vs note jugee + baseline comparative + supervision humaine),
l'ADR **ancrage + abstention deterministe**, la **frontiere clause-non-fiable**, temperature 0 pour les
parties deterministes, et un **threat model** ; hexagonal ; bornes + fail-safe. Puis epics/stories
shardes. Repo propre `contract-clause-risk-explorer`.
