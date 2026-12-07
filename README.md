# COM2043 Project 2 — Object-Oriented Expression & Rule Evaluation System

Bu proje, bir dosyadan okunan kuralları her veri kaydı için değerlendiren nesne yönelimli bir kural motorudur. Her kural bir ifade ağacı olarak temsil edilir. Aynı ağaç, her kaydın kendi değişken değerleriyle yeniden değerlendirilir.

Bu depoda şu anda proje yönergesi ve örnek girdi bulunuyor. Uygulamanın Python ile geliştirilmesi planlanıyor.

**Son teslim** · 27 Aralık 2026. [Proje yönergesi](COM2043_Project2.pdf)

## Girdi biçimi

[`input.txt`](input.txt) iki bölümden oluşur. `[RULES]` bölümünde her satır `KURAL_ADI | PREFIX_İFADE` biçimindedir. Prefix gösterimde operatör, işlenenlerden önce gelir. `[RECORDS]` bölümündeki her satır `KAYIT_ID | anahtar=değer, anahtar=değer, ...` biçimindedir. `#` ile başlayan satırlar açıklama satırıdır.

```text
[RULES]
SCHOLARSHIP | AND ( >= gpa 3.50 ) ( >= credits 60 )

[RECORDS]
STU-01 | gpa=3.65, credits=72
```

Bu örnekte öğrencinin not ortalaması en az 3.50 ve kredi sayısı en az 60 olduğu için sonuç `SCHOLARSHIP -> TRUE` olur. Eşik değerlerini değiştirmek veya yeni bir kural eklemek için `[RULES]` bölümünü düzenleyebilirsin.

Örnek dosyayı çalıştırmaya hazırlarken PDF’den kopyalanan `Plaintext` satırını kaldır ve `STU-01`, `STU-02` ve `STU-03` kayıtlarının devam satırlarını ilgili kayıt satırlarıyla birleştir.

## Tasarım

| Bileşen | Görevi |
| --- | --- |
| `Expr` | Soyut temel sınıf. `evaluate(context)` ifadeyi hesaplar, `validate()` yapıyı ve türleri denetler, `to_string()` ifadeyi okunabilir infix biçiminde gösterir. |
| Yaprak ifadeler | `NumberLiteral` ve `BoolLiteral` sabit değerleri, `VariableExpr` ise kayıttan okunacak bir değişkeni temsil eder. |
| Aritmetik ifadeler | `AddExpr`, `SubExpr`, `MulExpr` ve `DivExpr` iki sayısal alt ifadeyi değerlendirir. |
| Karşılaştırma ve mantıksal ifadeler | `CompareExpr` sayısal değerleri `==`, `!=`, `<`, `<=`, `>` ve `>=` ile karşılaştırır. `AndExpr`, `OrExpr` ve `NotExpr` mantıksal değerlerle çalışır. |
| `Context` | Tek bir kaydın değişkenlerini kapsüller. Değişkenlere `set(name, value)`, `get(name)` ve `has(name)` üzerinden erişilir. |
| `Rule` | Kural adını, ifade ağacını ve karar etiketini tutar. |
| Dosya okuyucu ve ana program | Girdiyi ayrıştırır, kuralları tüm kayıtlara uygular ve sonuçları özetler. |

Composite tasarımında bir işlemin alt ifadeleri de `Expr` nesneleridir. Bir düğüm alt ifadelerin `evaluate(context)` metodunu özyinelemeli olarak çağırır. Çalışacak metot, düğümün gerçek sınıfına göre polimorfik olarak seçilir.

`AND` işleminin sol tarafı `FALSE` ise, `OR` işleminin sol tarafı `TRUE` ise sağ taraf atlanır. Bu davranışa *short-circuit evaluation* denir. Tanımsız değişkenler, sıfıra bölme, tür uyuşmazlıkları ve bozuk girdi satırları programı durdurmadan raporlanır.

## Beklenen çıktı

Program, yüklenen kuralları infix biçiminde gösterir. Ardından her kayıt için kural sonuçlarını `TRUE`, `FALSE` veya `ERROR` olarak yazdırır. Yönergedeki dört kayıt ve dört kural için 16 değerlendirme beklenir. Özet **7 TRUE, 6 FALSE ve 3 ERROR** sonucudur. Örneğin `STU-03` kaydında `completed_tasks=0` olduğu için `SAFE_RATIO` sıfıra bölme hatası verir.

## Teslim edilecekler

- **Kaynak kodu ve README.** İfade sınıfları, `Context`, dosya okuyucu ve ana program ayrı modüllerde olacak. Uygulama hazır olduğunda çalıştırma komutu README’ye eklenecek.
- **Test dosyaları.** Yönergede verilen `input.txt` ve en az iki ek girdi dosyası. Testler iç içe ifadeleri, kısa devreyi, tür uyuşmazlıklarını ve çalışma zamanı hatalarını kapsayacak.
- **Tasarım raporu.** 3–4 sayfalık PDF. UML sınıf diyagramını, Composite tasarımını ve polimorfizmi, kısa devreyi, hata yönetimini ve iş bölümünü açıklayacak.
