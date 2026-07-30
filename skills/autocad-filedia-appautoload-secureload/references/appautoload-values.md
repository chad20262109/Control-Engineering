# APPAUTOLOAD bitcodes

`APPAUTOLOAD` controls when AutoCAD loads plug-in application bundles. It is saved in the current user's settings.

| Bit | Meaning |
| --- | --- |
| `0` | Do not automatically load plug-in applications |
| `1` | Display messages while loading plug-in applications |
| `2` | Load plug-in applications at startup |
| `4` | Load plug-in applications when a new drawing opens |
| `8` | Load plug-in applications when they appear in the plug-ins folder |

Combine documented bits by addition. `14` means `2 + 4 + 8` and is the documented initial value, but restoration must use the value captured before isolation rather than assuming `14`.

Source: [Autodesk APPAUTOLOAD system-variable documentation](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-Core/files/GUID-33E75B9A-93AC-4FBF-B941-0F99A6AC3617.htm).
