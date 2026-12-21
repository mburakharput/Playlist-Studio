# Playlist Studio testleri

Güncel Windows testleri proje kökünden:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\scripts\test-local-windows.ps1" -IncludeApplicationTests
```

Yalnız Python uygulama testleri: `py -3 -B -m unittest discover -s tests -v`.

Güncelleyici, güven ve imza testleri: `py -3 -B -m unittest discover -s update_tests -v`.

Eski 3.3 uygulamasına özgü kök düzeyindeki testler teslimden çıkarıldı;
güncel uygulama testleri `tests/` ve `update_tests/` içindedir.
