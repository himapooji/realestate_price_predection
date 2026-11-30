import os
import sys
import threading

from django.apps import AppConfig


class UserConfig(AppConfig):
    name = 'User'

    def ready(self):
        # Train the price model in the background when the dev server starts,
        # so the first estimate is not slow.
        if 'runserver' not in sys.argv:
            return
        if os.environ.get('RUN_MAIN') != 'true' and '--noreload' not in sys.argv:
            return

        def warm():
            try:
                from .predictor import get_model
                get_model()
            except Exception as exc:  # never block the server
                print("Model warm-up failed:", exc)

        threading.Thread(target=warm, daemon=True).start()
