from domain.repositories.push_notifier import IPushNotifier
from domain.repositories.user_repository import IUserRepository

# 3 créneaux dans la journée, ton de plus en plus direct — jamais culpabilisant,
# toujours factuel (temps restant), cohérent avec le reste de l'app (voir
# StreakBand/ProgressBar : célébration sobre, pas de pression).
_MESSAGES = {
    "morning": {
        "streak": ("Ta série de {n} jours t'attend 🔥", "Un verset, une minute, et elle continue."),
        "fresh": ("Un nouveau jour de lecture", "Ton verset du jour t'attend, dans l'ordre où tu l'as laissé."),
    },
    "evening": {
        "streak": ("Ta série de {n} jours touche à sa fin aujourd'hui", "Il te reste quelques heures pour la garder."),
        "fresh": ("Toujours temps de commencer aujourd'hui", "Ton verset du jour est là, ça prend une minute."),
    },
    "last_call": {
        "streak": ("Dernière chance pour ta série de {n} jours", "Minuit approche."),
        "fresh": ("Dernier rappel pour aujourd'hui", "Ton verset t'attend encore quelques heures."),
    },
}


class SendStreakReminders:
    def __init__(self, user_repo: IUserRepository, notifier: IPushNotifier):
        self.user_repo = user_repo
        self.notifier = notifier

    def execute(self, variant: str) -> int:
        """Envoie le rappel `variant` ('morning' | 'evening' | 'last_call') aux
        utilisateurs n'ayant pas encore lu aujourd'hui. Retourne le nombre de
        notifications effectivement envoyées."""
        if variant not in _MESSAGES:
            raise ValueError(f"Variante de rappel inconnue: {variant}")

        sent = 0
        for user in self.user_repo.list_for_streak_reminder():
            if not user.push_token:
                continue

            kind = "streak" if user.current_streak > 0 else "fresh"
            title, body = _MESSAGES[variant][kind]
            title = title.format(n=user.current_streak)

            delivered = self.notifier.send(user.push_token, title, body)
            if not delivered:
                self.user_repo.update_push_token(user.id, None)
                continue
            sent += 1

        return sent
