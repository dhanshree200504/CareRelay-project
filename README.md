# CareRelay — deployable foundation

CareRelay is the new working product name. Trademark availability has not been checked.

## Run locally
Requires Python 3.12 or later. Set ADMIN_EMAIL and ADMIN_PASSWORD (14 or more characters) in your environment, then run `python server.py`. Open http://localhost:8080. The initial administrator is created only on the first startup. Credentials are never supplied in this package.

## Docker deployment
Set the same variables, then run `docker compose up --build -d`. The app binds to localhost:8080. Put an HTTPS reverse proxy in front of it before remote access. Persistent SQLite data is in the hospital-data volume. Use a separate deployment and volume for each hospital. Do not expose the Python server directly to the internet.

## Implemented
- Password hashing with scrypt; expiring server-side sessions; logout.
- Administrator staff-account provisioning and role permissions checked by the server.
- Persistent patient registration and registry for administrators, doctors and nurses.
- Server-generated audit trail for registrations and account creation.
- Docker image running as an unprivileged user and persistent database volume.
- Responsive browser interface; no sample patient records seeded.

## Release status
This is an early deployable foundation, not a finished commercial hospital system. The original single-file demonstration is separate. The patent's bed allocation, doctor rounds, nurse tasks, ambulance transit, trolley workflows, patient portal, AI agents and camera monitoring are not implemented in this server-backed release.

Before hospital deployment: implement and test those workflows, patient-level authorization, password reset/change, account disablement, MFA/SSO, rate limiting, backup and restore automation, encrypted hosting/storage, monitoring, audit retention and tamper protection, migrations, concurrency/load testing, and independent security review. Clinical scoring, protocols, drug recommendations and device interfaces require qualified clinical validation. No certification or regulatory compliance is claimed.

## Backup
Stop the application before copying the SQLite database from the persistent volume. Restart after the copy. Test restoration in a separate deployment before relying on backups. Do not commit database files or environment credentials to source control.

## Validation performed
Python compilation and HTML generation succeeded. Docker is unavailable on the authoring machine; container startup and browser end-to-end behavior have not been verified.
