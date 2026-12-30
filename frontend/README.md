# Saathi Flutter client

Follow the [project setup](../README.md) to start the API and run this client. The [design guide](../docs/design.md) covers typography, artwork and controls. The [screen workflows](../docs/Frontend_API.md) map requests to each journey.

- [App entry](lib/main.dart) starts the client.
- [Routing](lib/app/router.dart) connects feature screens.
- [Dashboard shell](lib/app/dashboard_shell.dart) owns the main navigation.
- [Shared components](lib/shared/widgets/) include Safar controls, buttons, state views and badges.
- [Service reads](lib/shared/service_read.dart) support the connected screens.
- [Tests](test/) include compact and wide viewports, language variants, speech chunks and response parsing.
