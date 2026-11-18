# Initial import setup notes

## Deployment blocker

This repository is a Django REST API that requires a runtime server and a
database. It does not contain a static frontend build or a supported generated
Payload/Next.js deployment target.

- `figma make verify-bootstrap` succeeds with the isolated preview settings.
- `figma make verify-deploy-preview --skip` succeeds because no safe static
  preview artifact exists.
- `figma make verify-deploy` fails because `.figma/make/deploy` is intentionally
  absent. A static adapter would publish files without the Django API and would
  be misleading.

To enable publishing, add a supported runtime deployment target for Django or a
separate static frontend that can operate against a deployed API, then configure
the matching `.figma/make/deploy` script.

## Security issue in imported source

`config/settings.py` contains plaintext Django and PostgreSQL credentials and
permissive host/CORS settings. Rotate the exposed credentials and move them to
secure environment configuration before production use.
