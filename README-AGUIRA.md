# Gateway — Aguira

Compatible avec les contrats de main (6c40fc2) : ChatRequest, ChatResponse,
Provider.generate(prompt), State et Turn. Le serveur conserve /, /health et /chat.

## Lancer
```powershell
python -m pip install -r requirements-aguira.txt
python -m uvicorn gateway.main:app --reload
python -m pytest tests/test_gateway_aguira.py tests/gateway tests/contract -q
```

FakeProvider par défaut (aucune clé, aucun GPU). Pour Ollama, démarrer le modèle
local puis définir SOCRATE_PROVIDER=ollama dans l'environnement. SOCRATE_DB_PATH
configure le fichier SQLite (par défaut ~/.socrate/sessions.sqlite3, hors Git).

## Routage
Le State complet est sauvegardé à chaque tour. Le seuil k=2 est provisoire,
versionné et à valider avec C. Seuls les TestReport renvoyés par Engine comptent :
deux échecs consécutifs après un indice 4 permettent le passage au cloud au tour
suivant. Sans rapport, pas d'escalade. Le mode API reste actif pour la session.
Le moteur reçoit l'historique complet ; le moteur provisoire A ne l'exploite pas
encore entièrement dans son prompt.

## Limites et intégration restante
- Le moteur A actuellement sur main ne produit aucun TestReport. Il faut son
  moteur réel pour déclencher l'escalade en conditions réelles.
- ApiProvider et le journal de coûts sont du ressort d'Alfred. create_app accepte
  un provider API injectable ; l'appel échoue explicitement (503) si absent.
- Pas de route HTTP permettant au client de fabriquer un résultat de test.
- Pas d'exécution du code étudiant par le gateway. Authentification, isolation
  des sessions et politique de conservation à définir avant un pilote public.
- Les conflits existants doivent être résolus et CI/relecture restent requis.
