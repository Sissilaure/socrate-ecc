# Journal de Sylviane

## Rôle et module
Je suis product owner de l'équipe B. Mon module est l'intégration des modèles locaux (SLM) avec Ollama, dans gateway/slm/, avec le benchmark dans gateway/bench/.

## Décisions
- 27 déc. Je démarre avec deux petits modèles, Qwen3.5 2b et Gemma 3 1b, en Q4, car mon PC a 8 Go de RAM.
- 27 déc. Je désactive le mode de réflexion de Qwen3.5 pour les réponses aux étudiants, car il rend la réponse beaucoup trop lente.
- Le contrat Provider de main (PR #10) fait référence. 

## Impasses
- Mes PR #2 et #3 (contrats) sont restées sans relecture pendant trois semaines. Entre-temps, la PR #10 a fusionné d'autres contrats dans main, ce qui a créé des conflits. Je les ai fermées.
- Mes premiers essais avec Qwen3.5 2b et Gemma 3 1b donnent des questions peu utiles quand le modèle doit trouver seul le bug.

## Mesures
Qwen3.5 2b en Q4_K_M sur mon PC. Environ 10 tokens par seconde, et 7 à 8 secondes de chargement à la première requête.

## Usage de l'IA
1. Comprendre le flux Git du projet (branches, PR, conflits de fusion).
2. Comparer les modèles locaux disponibles sur Ollama, avec vérification des tailles sur ollama.com.
3. Interpréter mes mesures de vitesse et de qualité.

## À faire
Écrire OllamaProvider, puis le script de benchmark.