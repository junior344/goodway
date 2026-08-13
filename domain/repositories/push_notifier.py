from abc import ABC, abstractmethod

class IPushNotifier(ABC):
    """Port vers un service d'envoi de notifications push (Expo Push API)."""

    @abstractmethod
    def send(self, push_token: str, title: str, body: str) -> bool:
        """Retourne False si le token n'est plus valide (à effacer côté appelant)."""
        pass
