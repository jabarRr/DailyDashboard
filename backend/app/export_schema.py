"""Prints the API schema, which `npm run types` turns into TypeScript types."""

import json

from app.main import app

if __name__ == "__main__":
    print(json.dumps(app.openapi()))
