"""Testlerde ortak kullanılan beklenen sonuçlar (test kahini kararları)."""

# Geçersiz girdi içeren bir istek reddedilmelidir. Hangi kodla reddedileceği konusunda
# belirtim ile HTTP standardı ayrışır:
#   - Belirtim: 405 ("Invalid input" / "Validation exception")
#   - HTTP (RFC 9110): 405 "Method Not Allowed" demektir; geçersiz veri için doğru kod 400'dür
# Sunucu sözdizimi hatalarında 400 döndürür (bkz. bulgular B13). Olumsuz testlerin asıl sorusu
# "istek reddedildi mi?" olduğundan ikisi de kabul edilir. Böylece API bir hatayı hangi kodla
# düzeltirse düzeltsin xfail(strict=True) işaretli testler bunu fark eder.
GECERSIZ_GIRDI_KODLARI = (400, 405)
