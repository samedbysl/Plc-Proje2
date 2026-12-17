# Kural motoru nasıl çalışıyor?

Hocaya kodu anlatırken şu sorudan başlayabilirsin: “Aynı burs kuralı bir öğrenci için doğru, diğeri için yanlış sonucu nasıl veriyor?” Kuralın yapısı dosya yüklenirken bir kez kuruluyor. Öğrenciler arasında değişen şey, değişkenlerin değerlerini taşıyan `Context` nesnesi.

## 1. Bir kuralı baştan sona izle

Örnek dosyadaki şu satırı kullanalım.

```text
BONUS_PASS | >= ( + ( * midterm 0.4 ) ( * final 0.6 ) ) 70.0
```

1. `main()` dosyayı açıp `load(source)` çağrısını yapar. `load`, `|` işaretinden kural adını ve ifadeyi ayırır.
2. `parse_expression` ilk operatör olarak `>=` görür. Bu operatörün iki çocuğu gerekir. Sol çocuk toplama ağacı, sağ çocuk `NumberLiteral(70.0)` olur.
3. Toplamanın sol ve sağ çocukları iki ayrı `MulExpr` nesnesidir. Örneğin soldakinin çocukları `VariableExpr("midterm")` ve `NumberLiteral(0.4)` olur. Parantezler ağacın sınırını belirtir. Bellekte ayrı bir parantez düğümü yaratılmaz.
4. `Rule` oluşturulunca ağaç doğrulanır. Çarpma sayı üretir, toplama iki sayıyı birleştirir, karşılaştırma boolean üretir. `midterm` değişkeninin gerçek değerini ancak bir kayıt sağlayabilir.
5. `STU-01` değerlendirilirken sol çarpım `80 * 0.4 = 32`, sağ çarpım `85 * 0.6 = 51` verir. Toplama `83`, karşılaştırma `83 >= 70.0` için `True` döndürür.
6. `Decision` içinde karar `True`, hesaplanan değer `83.0`, karar etiketi `BONUS_PASS` olur. Ekrana `BONUS_PASS -> TRUE (Computed: 83.00)` yazılır.
7. `STU-02` için aynı ağaca yeni bir bağlam verilir. `60 * 0.4 + 65 * 0.6 = 63` olduğundan sonuç `FALSE` olur. Kural tekrar ayrıştırılmaz.

## 2. context.py — Bir kaydın belleği

| Kod | Görevi ve gerekçesi |
| --- | --- |
| `Number = int \| float`, `Value = Number \| bool` | Fonksiyonların kabul ettiği değerleri anlatan tür takma adlarıdır. Python bu açıklamalara bakarak çalışırken tür kontrolü yapmaz. Bu yüzden ayrıca kontrol fonksiyonları vardır. |
| `Kind` | Doğrulamada kullanılan iki tür adını belirtir. `validate()` tarafından dönen `None`, değişkenin türünün henüz bilinmediğini anlatır. |
| `EngineError`, `DivisionByZero` | Beklenen girdi ve değerlendirme hatalarını temsil eder. İkincisi birinciden türediği için genel hata yakalayıcısı ikisini de yakalayabilir. |
| `check_name(name)` | Adın tamamını düzenli ifadeyle sınar. İlk karakter harf veya alt çizgi olabilir. Sonraki karakterlerde rakam da olabilir. Ayrılmış operatör ve boolean adlarını engeller. |
| `number(value, where)` | Tam sayı veya sonlu ondalık sayı ister. Python'da `isinstance(True, int)` doğru olduğu için burada tam tür kontrol edilir. `where` hatanın hangi işlemde çıktığını belirtir. |
| `boolean(value, where)` | Yalnızca gerçek bir `bool` kabul eder. Örneğin `AND` içinde sayısal `1` kullanmak hatadır. |
| `Context.__init__` | Her nesne için yeni boş bir `_bindings` sözlüğü açar. Başındaki alt çizgi, bunun sınıfın iç ayrıntısı olduğunu belirten Python geleneğidir. |
| `set(name, value)` | Adı ve değeri kontrol ederek sözlüğe yazar. Var olan anahtarı program içinden güncelleyebilir. Dosyada aynı kayda iki kez aynı anahtarın yazılmasını okuyucu ayrıca yakalar. |
| `has(name)`, `get(name)` | İlki üyeliği sınar. İkincisi değeri döndürür, eksikse `Undefined variable` hatası verir. Sözlükteki `0` ve `False` da geçerli değerlerdir. |

## 3. expressions.py — Ağaç ve işlemler

`Expr(ABC)` tüm ifade sınıflarının temelidir. `@abstractmethod` işaretli metotları tamamlanmamış bir sınıftan nesne üretilemez. Bir `Expr` referansı üzerinden şu üç temel soru sorulabilir.

| Metot | Örneğin `(+ credits 5)` için |
| --- | --- |
| `validate()` | İki çocuk olduğunu ve bilinen türlerinin sayısal olduğunu denetler. Dönüş türü `"number"` olur. |
| `to_string()` | `(credits + 5)` üretir. Değişkenin değerini okumadan ağacı gösterir. |
| `evaluate(context)` | İlgili kayıttan `credits` değerini alıp 5 ekler. Değer boolean ise hata üretir. |

**Yapraklar.** `NumberLiteral` sayısal sabiti, `BoolLiteral` boolean sabiti saklar. Değerlendirme sırasında kendi değerlerini döndürürler. Boolean değerler metinde `TRUE` veya `FALSE` olur. `VariableExpr` değişken adını saklar. `validate` adı denetler, `to_string` adı gösterir, `evaluate` ise `context.get(self.name)` çağırır. Yapraklarda başka çocuğa gidilmediği için özyineleme burada biter.

**İki çocuklu düğümler.** `BinaryExpr` sınıfında `left` ve `right` birer `Expr` nesnesidir. `to_string` iki çocuğun metni arasına operatörü koyup parantez ekler. `validate`, her iki çocuk için `require_child` çağırır. Bu yardımcı önce çocuğun bir ifade olduğunu, sonra bilinen türünün beklenen türle uyuştuğunu kontrol eder. `operand_kind`, `result_kind` ve sabit operatör sembolleri sınıflar arasında paylaşılan işlem tanımlarıdır. Bir karşılaştırma düğümünün sembolü kendi nesnesinde tutulur.

**Dört işlem.** `ArithmeticExpr.evaluate` sol ve sağ çocuğu sırayla değerlendirir, iki değeri sayı olarak kontrol eder ve `self.calculate(left, right)` çağırır. Yürütülen `calculate`, nesnenin sınıfına bağlıdır. `AddExpr` için `operator.add`, `SubExpr` için `operator.sub`, `MulExpr` için `operator.mul` kullanılır. `staticmethod` sayesinde bu fonksiyonlara fazladan bir `self` gönderilmez. `DivExpr.calculate` paydayı kontrol eder, sıfırsa `DivisionByZero` üretir, diğer durumda Python'un gerçek bölme işlemini yapar. Taşan veya sonsuza giden ondalık sonuçlar hata olarak bildirilir.

**Karşılaştırma.** `CompareExpr.operators` tablosu altı sembolü Python işlem fonksiyonlarıyla eşleştirir. Örneğin `">="` için `operator.ge` seçilir. `validate` sembolü denetleyip `super().validate()` ile ortak çocuk kontrollerini çalıştırır. `evaluate_for_rule` önce sol ve sağ sayıyı bulur, ardından `(karar, sol_sayı)` döndürür. `evaluate` çağrısında yalnız karar alınır. Böylece dıştaki bir karşılaştırma `Computed` değerini gösterebilir ve çocuklar ikinci kez değerlendirilmez. Diğer düğümlerin temel sınıftan aldığı `evaluate_for_rule` ise `(değer, None)` döndürür.

**Mantık ve kısa devre.** `AndExpr` içinde sol çocuk yanlışsa Python'un `and` işlemi sağdaki metot çağrısına geçmez. `OrExpr` içinde sol çocuk doğruysa `or` sağdaki çağrıyı atlar. Sağ çocuğu önceden bir değişkene hesaplayıp sonra `and` kullanmak bu özelliği bozardı. `NotExpr` bir çocuk tutar ve onun boolean değerini tersine çevirir. Denetleme zamanında iki dalın da yapısı incelenir. Çalışma zamanında bir dalın içindeki eksik değişken veya sıfır payda ancak o dala girilirse hata üretir.

Kendi örneklerimizdeki `AND (!= count 0) (>= (/ total count) 10)` ifadesinde `count=0` iken sol taraf yanlıştır. Sağ tarafa geçilmediği için kayıtta `total` bile bulunmasa sonuç güvenle `FALSE` olur. `AND FALSE 1` ise statik doğrulamada hatalıdır, çünkü sayı sabitinin türü kayıt gelmeden bilinir.

## 4. parser.py — Metnin nesnelere dönüşmesi

- `literal(token)` boolean sabitleri ve sayıları tanır. `-2`, `.5`, `3.50`, `2e1` desteklenir. `3.50` değeri `float` olarak saklandığı için infix çıktısı `3.5` olur. Sabit olmayan metin için `None` döner. `0` ve `False` değerleri geçerli olduğu için çağıran kod `is not None` kullanır.
- `_NUMBER.fullmatch`, token'ın tamamının sayı biçimine uymasını ister. Baş ve üs işaretlerinde `[+-]?` isteğe bağlı artı/eksi, `[0-9]+` bir veya daha çok rakam demektir. Ondalık nokta ve bilimsel gösterim kendi gruplarıyla tanınır.
- `parse_expression(source)`, parantezleri ayrı token olarak çıkartır. `deque` soldan tüketilebilen bir kuyruktur. İç fonksiyon `read(depth)` her çağrıda bir tam ifade okuyup bir `Expr` döndürür.
- `read` bir açılış parantezinde alt ifadeyi okur ve kapanış parantezi bekler. `NOT` bir çocuk okur. İkili operatör önce sol sonra sağ çocuğu okur. `_BINARY[op](left, right)` tablodan sınıfı seçer ve o sınıfın nesnesini oluşturur.
- Karşılaştırma için iki çocuk ve sembol `CompareExpr` nesnesine gider. Yaprak söz konusuysa sabit veya geçerli bir değişken adı kullanılır. Kök tamamlandığında kuyrukta kalan token hatadır. Bu kontrol olmasa `TRUE FALSE` girdisinin son kısmı sessizce kaybolurdu.
- Eksik çocuk, fazla token ve eşleşmeyen parantez ayrı hatalardır. Derinlik sınırı 80'dir. İç içe gruplar ve operatörler bu sayıya dahildir. Bu sınır, çok derin bir girdinin Python çağrı yığınını tüketmesini önler.

## 5. loader.py — Bölümler ve hata sonrası devam

`InputData` üç liste taşır: kurallar, `(kayıt_kimliği, Context)` çiftleri ve girdi tanıları. `field(default_factory=list)` her yüklemede yeni bir liste oluşturur.

1. `logical_lines` satırları 1'den numaralandırır, açıklamaları ve boşlukları ayıklar. İlk içerik satırı `Plaintext` ise geçer. Bu ayrıntı repodaki örnek dosyayı doğrudan kullanmayı sağlar.
2. `[RECORDS]` altında virgülle biten bir satırı `pending` içinde tutar. Uygun bir bağlama satırı gelirse birleştirir. Yeni kayıt veya bölüm gelirse önce bekleyen girdiyi kendi başlangıç satırıyla iletir. Eksik bir kayıt sonraki geçerli kaydı yutmaz. `yield`, çifti okuyucuya verip fonksiyonu bir sonraki isteğe kadar duraklatır.
3. `load`, bölüm başlıklarını takip eder. Kural için metni `parse_expression` ile ağaca çevirip `Rule` oluşturur. Üçüncü alan verilmişse karara o etiket eklenir. Kayıt için `parse_record` çalışır. Adlar ilgili bölüm içinde benzersizdir.
4. `parse_record` virgülle ayrılan her parçayı ilk `=` işaretinden böler. Anahtar, değer ve tekrar kontrolünden sonra sonucu o kaydın `Context` nesnesine ekler. Bir çift bozuksa dış listeye o kaydın hiçbir kısmı eklenmez.
5. Bir satır `EngineError` üretirse `load` satır numarası ve mesajı saklar, sonraki satıra geçer. İsim ancak giriş başarıyla eklendiğinde kullanılmış sayılır. Dosya bittiğinde eksik bölüm başlıkları da raporlanır.

## 6. rules.py ve main.py — Karardan özete

| Kod | Çalışma anı ve etkisi |
| --- | --- |
| `Rule.__post_init__` | Dataclass kurucusu alanları atadıktan hemen sonra çalışır. Kökün bilinen türü boolean olmalıdır. Kök bir değişkense tür denetimi kayıt gelince tamamlanır. |
| `Rule.evaluate(context)` | Kökten karar ve varsa karşılaştırılan sayıyı alır. Sıfıra bölmede hata mesajına kuralın bütün infix ifadesini ekler. Sonuç doğruysa etiketi, yanlışsa `None` değerini `Decision` içine yazar. |
| `Decision` | `passed` kararın boolean değeridir. `computed` dış karşılaştırmanın sol sayısıdır. `action` etkinleşen etikettir. Bu nesne sayesinde arayüz ile hesaplamanın sorumlulukları ayrılır. |
| `decimal_text` | Hesaplanan değeri iki ondalık haneyle sunar. Tam sayılara doğrudan `.00` eklenir, böylece büyük tam sayılar gösterim için önce `float` türüne çevrilmez. |
| `run(data, output)` | Kuralları infix olarak listeler, yükleme tanılarını yazar ve iç içe iki döngüyle önce kaydı, ardından kuralı seçer. Her çift için tek karar sayar. Hata yakalama iç döngüdedir, dolayısıyla bir hata kalan kuralları durdurmaz. |
| `main()` | `argparse` ile isteğe bağlı dosya yolu alır. Yol verilmezse `__file__` üzerinden programın yanındaki `input.txt` bulunur. `utf-8-sig` hem başında BOM olan hem normal UTF-8 dosyaları okur. `with` bloğu çıkışta dosyayı kapatır. |
| `if __name__ == "__main__"` | Dosya doğrudan çalıştırılırsa `main()` çağrılır. Testler modülü içe aktardığında CLI açılmaz. `SystemExit` sonuç kodunu işletim sistemine iletir. |

`Passed`, `Failed` ve `Errors` ayrı sayaçlardır. `Failed`, geçerli bir kuralın o kayıt için yanlış çıkmasıdır. `Errors`, o çiftin sonucunun hesaplanamadığını gösterir. Toplam bu üçünün toplamıdır. Örnek dosyada `STU-04` için `SCHOLARSHIP` doğrudan yanlış olur. `HONOR_ROLL` da yanlış olur ve içteki `AND` kısa devre yaptığı için eksik `community_service` okunmaz. Diğer iki kural gerçekten eksik olan `midterm` ve `total_points` değerlerine ulaşınca hata üretir.

## 7. Testler neyi kanıtlıyor?

[Otomatik test dosyasında](tests/test_engine.py) `ExpressionTests` düğümleri ve bağlamı, `FileTests` bütün dosya akışını kontrol eder. `evaluate` yardımcı fonksiyonu küçük bir ifadeyi verilen bağlamla çalıştırır. `run_fixture` girdi dosyasını yükler, ekrana gidecek metni `StringIO` içinde toplar.

| Test veya test grubu | Yakalamaya çalıştığı hata |
| --- | --- |
| `test_arithmetic_order_literals_and_infix`, `test_every_comparison` | Çıkarma ve bölmede çocukların ters okunması, gruplamanın kaybolması, eşitlik sınırındaki karşılaştırma hataları. |
| `test_short_circuit_and_live_branches`, `test_static_and_record_dependent_types` | Atlanan dalı gereksiz çalıştırmak, gereken dalı atlamak, boolean ile sayıyı karıştırmak. |
| `test_invalid_trees_built_directly`, `test_rule_result_and_action` | Parser kullanılmadan oluşturulan bozuk çocuklar, geçersiz karşılaştırma, sayısal kök ve yanlış kararda etkinleşen etiket. |
| `test_computed_value_uses_one_lookup` | Çıktıya `Computed` yazmak için ifadeyi ikinci kez hesaplamak. `CountingContext` değişken erişimlerini sayar. |
| `test_invalid_input_and_numeric_range`, `test_context_isolation_and_overwrite` | Fazla/eksik token, aşırı derinlik, taşma, geçersiz isim/değer ve kayıtlar arasında veri sızıntısı. |
| `test_supplied_input_matches_every_output_line` | Resmî örneğin herhangi bir kararını, sayı biçimini, hata metnini veya özetini değiştirmek. Beklenen metin ayrı bir dosyadan okunur. |
| `test_nested_fixture`, `test_error_fixture_recovers` | Ek girdilerde etiket ve özetin, satır numaralarının ve hatadan sonraki sağlam kaydın sonucunun değişmesi. |
| `test_bad_wrapped_record_does_not_swallow_next_record`, `test_sections_duplicates_and_empty_fields` | Devam satırını yanlış kayda bağlamak, yinelenen veya eksik bölümü, boş alanı ya da yinelenen kaydı kabul etmek. |
| `test_cli_default_path_exit_codes_and_encoding` | Komutu başka bir klasörden çalıştırırken örnek dosyayı bulamamak, bozuk kodlamada veya eksik dosyada denetimsiz kapanmak. |

`assertEqual` değerlerin eşitliğini, `assertIs` tam olarak beklenen boolean nesnesini, `assertRaisesRegex` beklenen istisna türünü ve mesajını denetler. `subTest` aynı kontrolün farklı girdilerinde hangi girdinin başarısız olduğunu gösterir. CLI testi gerçek bir Python alt süreci başlatır, sonuç kodunu okur ve geçici dosyalarını işlem bitince temizler.

## 8. Dosyalar ve Python gösterimi

- `tests/nested_and_short_circuit.txt` içindeki üç kayıt, kısa devreyi iki yönde ve aritmetik gruplamayı dener. `STAFF` kaydında `active`, `suspended` ve `total` eksiktir. Çalıştırılan dallar bu değerleri istemediği için dokuz kararın tümü hesaplanır.
- `tests/errors_and_recovery.txt` bozuk kurallar ve kayıtlar içerir. Altı girdi tanısına rağmen üç kural ve dört kayıt kalır. On iki yürütmenin dördü çalışma zamanı hatası verir. Son kaydın üç kuralı da doğrudur.
- `tests/expected_output.txt` örnek için bağımsız karşılaştırma metnidir. `README.md` komutları ve dosya biçimini verir. `Design_Report.pdf` UML, tasarım gerekçesi, test sonuçları ve doldurulacak iş bölümü alanlarını içerir. `.gitignore` Python'un ürettiği `__pycache__/` klasörünü Git görünümünden ayırır.
- `self` üzerinde çalışılan nesnedir. `@dataclass` alanlardan kurucu üretir. `frozen=True` bir düğüm kurulduktan sonra alanlarının normal atamayla değiştirilmesini önler. `ClassVar` sınıfa ait ayarın kurucu parametresi yapılmasını engeller.
- `->` fonksiyonun beklenen dönüş türüdür. `T | None` değer bulunmayabileceğini gösterir. `_` tek başına kullanıldığında ihtiyaç duyulmayan dönüş parçasını tutar. Bir ismin başındaki `_` modül veya sınıf içi kullanımı işaretler.
- `raise ... from error` kullanıcıya daha anlamlı bir hata verirken ilk istisnayla bağlantıyı saklar. `print(..., file=output)` çıktının hedefini seçtirir. Aynı fonksiyon terminale ve testteki bellek tamponuna yazabilir. `f"{value:.2f}"` iki ondalık haneli görüntü üretir. Karşılaştırma biçimlendirmeden önce yapıldığı için ekrana yuvarlanan değer hesaplama sonucunu değiştirmez.

**Hocaya İngilizce olarak kısa anlatım.** “We parse each prefix rule once into an expression tree. Each record supplies its own context. The rule calls the root through the common Expr interface, and each node evaluates its children according to its own operation. AND and OR can skip their right child. A failed evaluation affects only the current rule and record pair.”
