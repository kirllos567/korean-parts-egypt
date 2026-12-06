INSERT INTO brands(slug,name_en,name_ar,sort) VALUES('hyundai','Hyundai','هيونداي',0);
INSERT INTO brands(slug,name_en,name_ar,sort) VALUES('kia','Kia','كيا',1);
INSERT INTO brands(slug,name_en,name_ar,sort) VALUES('genesis','Genesis','جينيسيس',2);
INSERT INTO brands(slug,name_en,name_ar,sort) VALUES('ssangyong-kgm','SsangYong / KGM','سانج يونج / KGM',3);
INSERT INTO brands(slug,name_en,name_ar,sort) VALUES('chevrolet-korea','Chevrolet (Korea-built)','شيفروليه (صناعة كورية)',4);
INSERT INTO brands(slug,name_en,name_ar,sort) VALUES('renault-korea','Renault Korea / Samsung','رينو كوريا / سامسونج',5);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('engine','Engine components','أجزاء الموتور',0);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('transmission','Transmission','الفتيس ونقل الحركة',1);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('brakes','Brakes','الفرامل',2);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('suspension','Suspension','العفشة',3);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('steering','Steering','الدركسيون',4);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('cooling','Cooling system','دورة التبريد',5);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('electrical','Electrical','الكهرباء',6);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('sensors','Sensors','الحساسات',7);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('filters','Filters','الفلاتر',8);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('body','Body parts','أجزاء الهيكل',9);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('bumpers','Bumpers','الإكصدامات',10);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('lights','Headlights & taillights','الفوانيس',11);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('interior','Interior','الصالون الداخلي',12);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('ac','Air conditioning','التكييف',13);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('accessories','Accessories','الإكسسوارات',14);
INSERT INTO categories(slug,name_en,name_ar,sort) VALUES('maintenance','Maintenance parts','قطع الصيانة',15);
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'elantra','Elantra','إلنترا',true FROM brands WHERE slug='hyundai';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'accent','Accent','أكسنت',true FROM brands WHERE slug='hyundai';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'verna','Verna','فيرنا',true FROM brands WHERE slug='hyundai';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'tucson','Tucson','توسان',true FROM brands WHERE slug='hyundai';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'i10','i10','i10',false FROM brands WHERE slug='hyundai';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'i30','i30','i30',false FROM brands WHERE slug='hyundai';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'santa-fe','Santa Fe','سانتافي',false FROM brands WHERE slug='hyundai';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'matrix','Matrix','ماتريكس',false FROM brands WHERE slug='hyundai';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'cerato','Cerato','سيراتو',true FROM brands WHERE slug='kia';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'sportage','Sportage','سبورتاج',true FROM brands WHERE slug='kia';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'rio','Rio','ريو',true FROM brands WHERE slug='kia';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'picanto','Picanto','بيكانتو',true FROM brands WHERE slug='kia';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'carens','Carens','كارينز',false FROM brands WHERE slug='kia';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'sorento','Sorento','سورينتو',false FROM brands WHERE slug='kia';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'g70','G70','G70',false FROM brands WHERE slug='genesis';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'g80','G80','G80',false FROM brands WHERE slug='genesis';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'gv70','GV70','GV70',false FROM brands WHERE slug='genesis';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'tivoli','Tivoli','تيفولي',false FROM brands WHERE slug='ssangyong-kgm';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'korando','Korando','كوراندو',false FROM brands WHERE slug='ssangyong-kgm';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'rexton','Rexton','ريكستون',false FROM brands WHERE slug='ssangyong-kgm';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'aveo','Aveo','أفيو',true FROM brands WHERE slug='chevrolet-korea';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'lanos','Lanos','لانوس',true FROM brands WHERE slug='chevrolet-korea';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'cruze','Cruze','كروز',false FROM brands WHERE slug='chevrolet-korea';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'captiva','Captiva','كابتيفا',false FROM brands WHERE slug='chevrolet-korea';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'qm6','QM6','QM6',false FROM brands WHERE slug='renault-korea';
INSERT INTO vehicle_models(brand_id,slug,name_en,name_ar,is_popular) SELECT id,'sm6','SM6','SM6',false FROM brands WHERE slug='renault-korea';
INSERT INTO governorates(code,name_en,name_ar) VALUES('CAI','Cairo','القاهرة');
INSERT INTO governorates(code,name_en,name_ar) VALUES('GIZ','Giza','الجيزة');
INSERT INTO governorates(code,name_en,name_ar) VALUES('ALX','Alexandria','الإسكندرية');
INSERT INTO governorates(code,name_en,name_ar) VALUES('QLY','Qalyubia','القليوبية');
INSERT INTO governorates(code,name_en,name_ar) VALUES('DKH','Dakahlia','الدقهلية');
INSERT INTO governorates(code,name_en,name_ar) VALUES('SHR','Sharqia','الشرقية');
INSERT INTO governorates(code,name_en,name_ar) VALUES('GHR','Gharbia','الغربية');
INSERT INTO governorates(code,name_en,name_ar) VALUES('MNF','Monufia','المنوفية');
INSERT INTO governorates(code,name_en,name_ar) VALUES('BHR','Beheira','البحيرة');
INSERT INTO governorates(code,name_en,name_ar) VALUES('KFS','Kafr El Sheikh','كفر الشيخ');
INSERT INTO governorates(code,name_en,name_ar) VALUES('DMT','Damietta','دمياط');
INSERT INTO governorates(code,name_en,name_ar) VALUES('PTS','Port Said','بورسعيد');
INSERT INTO governorates(code,name_en,name_ar) VALUES('ISM','Ismailia','الإسماعيلية');
INSERT INTO governorates(code,name_en,name_ar) VALUES('SUZ','Suez','السويس');
INSERT INTO governorates(code,name_en,name_ar) VALUES('FYM','Faiyum','الفيوم');
INSERT INTO governorates(code,name_en,name_ar) VALUES('BNS','Beni Suef','بني سويف');
INSERT INTO governorates(code,name_en,name_ar) VALUES('MNY','Minya','المنيا');
INSERT INTO governorates(code,name_en,name_ar) VALUES('AST','Asyut','أسيوط');
INSERT INTO governorates(code,name_en,name_ar) VALUES('SHG','Sohag','سوهاج');
INSERT INTO governorates(code,name_en,name_ar) VALUES('QNA','Qena','قنا');
INSERT INTO governorates(code,name_en,name_ar) VALUES('LXR','Luxor','الأقصر');
INSERT INTO governorates(code,name_en,name_ar) VALUES('ASW','Aswan','أسوان');
INSERT INTO governorates(code,name_en,name_ar) VALUES('RED','Red Sea','البحر الأحمر');
INSERT INTO governorates(code,name_en,name_ar) VALUES('NVL','New Valley','الوادي الجديد');
INSERT INTO governorates(code,name_en,name_ar) VALUES('MTR','Matrouh','مطروح');
INSERT INTO governorates(code,name_en,name_ar) VALUES('NSN','North Sinai','شمال سيناء');
INSERT INTO governorates(code,name_en,name_ar) VALUES('SSN','South Sinai','جنوب سيناء');
INSERT INTO payment_methods(code,name_ar,name_en,instructions_ar,instructions_en,provider,enabled,sort) VALUES('cod','الدفع عند الاستلام','Cash on delivery','ادفع كاش لما الشحنة توصلك.','Pay in cash when your parcel arrives.','manual',true,0);
INSERT INTO payment_methods(code,name_ar,name_en,instructions_ar,instructions_en,provider,enabled,sort) VALUES('bank_transfer','تحويل بنكي','Bank transfer','هنأكد معاك بيانات التحويل. الطلب بيتجهز بعد تأكيد وصول المبلغ.','We will confirm the transfer details with you. The order is prepared after the money is received.','manual',false,1);
INSERT INTO payment_methods(code,name_ar,name_en,instructions_ar,instructions_en,provider,enabled,sort) VALUES('paymob_card','كارت بنكي (Paymob)','Bank card (Paymob)','هتتحول لصفحة دفع Paymob الآمنة.','You will be redirected to the secure Paymob payment page.','paymob',false,2);
INSERT INTO roles(name,permissions) VALUES('Owner','{*}');
INSERT INTO roles(name,permissions) VALUES('Catalog manager','{dashboard,products,categories,vehicles,oem,inventory,reviews}');
INSERT INTO roles(name,permissions) VALUES('Sales','{dashboard,orders,customers,wholesale,requests,quotations,coupons}');
INSERT INTO roles(name,permissions) VALUES('Content editor','{dashboard,content,translations,seo}');
INSERT INTO settings(key,value) VALUES('store_name_ar','كوريان بارتس إيجيبت');
INSERT INTO settings(key,value) VALUES('store_name_en','KOREAN PARTS EGYPT');
INSERT INTO settings(key,value) VALUES('announcement_ar','قطع غيار للعربيات الكورية — ابعتلنا رقم الشاسيه ونراجع معاك التوافق');
INSERT INTO settings(key,value) VALUES('announcement_en','Parts for Korean cars — send us your VIN and we will check fitment with you');
INSERT INTO settings(key,value) VALUES('whatsapp_number','');
INSERT INTO settings(key,value) VALUES('phone','');
INSERT INTO settings(key,value) VALUES('email','');
INSERT INTO settings(key,value) VALUES('address_ar','');
INSERT INTO settings(key,value) VALUES('address_en','');
INSERT INTO settings(key,value) VALUES('hero_title_ar','قطع غيار عربيتك الكورية، بالرقم الصح');
INSERT INTO settings(key,value) VALUES('hero_title_en','The right part number for your Korean car');
INSERT INTO settings(key,value) VALUES('hero_text_ar','دوّر برقم القطعة الأصلي أو اختار عربيتك. ولو مش متأكد، ابعت رقم الشاسيه وإحنا نراجعه.');
INSERT INTO settings(key,value) VALUES('hero_text_en','Search by OEM number or choose your vehicle. Not sure? Send your VIN and our team will check it.');
INSERT INTO settings(key,value) VALUES('hero_image','');
INSERT INTO settings(key,value) VALUES('bank_details','');
INSERT INTO currencies(code,symbol_ar,symbol_en,egp_rate) VALUES('EGP','ج.م','EGP',1);
INSERT INTO homepage_sections(key,sort) VALUES('brands',0);
INSERT INTO homepage_sections(key,sort) VALUES('models',1);
INSERT INTO homepage_sections(key,sort) VALUES('categories',2);
INSERT INTO homepage_sections(key,sort) VALUES('bestsellers',3);
INSERT INTO homepage_sections(key,sort) VALUES('new',4);
INSERT INTO homepage_sections(key,sort) VALUES('genuine',5);
INSERT INTO homepage_sections(key,sort) VALUES('aftermarket',6);
INSERT INTO homepage_sections(key,sort) VALUES('how',7);
INSERT INTO homepage_sections(key,sort) VALUES('trust',8);
INSERT INTO homepage_sections(key,sort) VALUES('whatsapp',9);
INSERT INTO homepage_sections(key,sort) VALUES('reviews',10);
INSERT INTO homepage_sections(key,sort) VALUES('newsletter',11);
INSERT INTO pages(slug,title_ar,title_en,body_ar,body_en) VALUES('about','من إحنا','About us','## متجر متخصص في العربيات الكورية
بنوفر قطع غيار وإكسسوارات وقطع صيانة للعربيات الكورية في مصر، للأفراد وللورش والتجار.

## طريقتنا
بنكتب على كل منتج نوعه (أصلي OEM أو تجاري) وحالته (جديد أو مستعمل أو مجدد) والشركة المصنّعة. ومش بنعرض توافق مع عربية إلا لما يكون متراجع.

إحنا متجر مستقل، وأسماء الشركات مذكورة للتعريف بالتوافق فقط.','## A store focused on Korean cars
We supply spare parts, accessories and service items for Korean vehicles in Egypt, to retail customers, workshops and traders.

## How we work
Every product states whether it is genuine OEM or aftermarket, its condition (new, used or refurbished) and its manufacturer. We only show vehicle fitment that has been checked.

We are an independent seller. Brand names are used only to describe compatibility.');
INSERT INTO pages(slug,title_ar,title_en,body_ar,body_en) VALUES('shipping','سياسة الشحن','Shipping policy','## التكلفة
مصاريف الشحن بتتحسب حسب المحافظة. لو مصاريف محافظتك لسه مش محددة، هنأكدها معاك قبل ما نجهز الطلب.

## المدة
مدة التوصيل بتختلف حسب المحافظة وتوفر القطعة، وبنأكدها وقت تأكيد الطلب.

## عند الاستلام
راجع الكرتونة ورقم القطعة قبل التركيب.','## Cost
Shipping is calculated by governorate. If a fee is not yet set for yours, we confirm it with you before preparing the order.

## Timing
Delivery time depends on your governorate and part availability, and is confirmed with your order.

## On delivery
Check the package and the part number before installation.');
INSERT INTO pages(slug,title_ar,title_en,body_ar,body_en) VALUES('returns','الاسترجاع والاستبدال','Return and refund policy','## قبل ما ترجع قطعة
كلمنا برقم الطلب. القطعة لازم تكون من غير تركيب وبحالتها وعبوتها.

## الحالات
لو وصلتك قطعة غلط أو تالفة، هنراجع الحالة ونرتب الاستبدال أو رد المبلغ. حقوقك حسب قانون حماية المستهلك المصري محفوظة.','## Before returning a part
Contact us with your order number. Parts should be uninstalled, in their original state and packaging.

## Cases
If you receive a wrong or damaged part we will review it and arrange a replacement or refund. Your rights under Egyptian consumer protection law are not affected.');
INSERT INTO pages(slug,title_ar,title_en,body_ar,body_en) VALUES('warranty','سياسة الضمان','Warranty policy','الضمان بيختلف من منتج للتاني. لو المنتج عليه ضمان هتلاقيه مكتوب في صفحته. لو مش مكتوب، اسألنا قبل الشراء.','Warranty differs by product. Where a warranty applies it is written on the product page. If none is written, ask us before buying.');
INSERT INTO pages(slug,title_ar,title_en,body_ar,body_en) VALUES('privacy','سياسة الخصوصية','Privacy policy','## البيانات اللي بنجمعها
الاسم والتليفون والعنوان والإيميل وبيانات العربية والمرفقات اللي بتبعتها.

## الاستخدام
لتنفيذ الطلبات والرد على الاستفسارات. مش بنبيع بياناتك. ومش بنخزن بيانات الكروت البنكية.

## حقوقك
تقدر تطلب تعديل أو مسح بياناتك.','## What we collect
Name, phone, address, email, vehicle details and attachments you send.

## Use
To fulfil orders and answer enquiries. We do not sell your data and we do not store card details.

## Your rights
You may ask us to correct or delete your data.');
INSERT INTO pages(slug,title_ar,title_en,body_ar,body_en) VALUES('terms','الشروط والأحكام','Terms and conditions','الأسعار بالجنيه المصري. الطلب بيتأكد بعد مراجعة التوفر. العميل مسؤول عن صحة بيانات العربية اللي بيبعتها. لو مش متأكد من التوافق اطلب مراجعة قبل الشراء.','Prices are in Egyptian pounds. Orders are confirmed after availability is checked. Customers are responsible for the accuracy of vehicle details they provide. If unsure about fitment, request a check before buying.');
INSERT INTO pages(slug,title_ar,title_en,body_ar,body_en) VALUES('faq','الأسئلة الشائعة','Frequently asked questions','## إيه الفرق بين الأصلي OEM والتجاري والمستعمل؟
**أصلي (Genuine OEM):** قطعة من الشركة المصنّعة للعربية أو موردها المعتمد وبتغليفها.
**تجاري (Aftermarket):** قطعة من مصنع مستقل، مش من الشركة المصنّعة للعربية.
**مستعمل:** قطعة اتركبت قبل كده، سواء كانت أصلية أو تجارية.

## أعرف رقم القطعة منين؟
من القطعة القديمة أو الفاتورة، أو ابعتلنا رقم الشاسيه.

## هل رقم الشاسيه بيأكد التوافق تلقائيًا؟
لا. فريقنا بيراجعه يدوي قبل ما يرد عليك.','## Genuine OEM, aftermarket and used: what is the difference?
**Genuine OEM:** supplied by the vehicle maker or its authorised supplier, in its packaging.
**Aftermarket:** made by an independent manufacturer, not by the vehicle maker.
**Used:** previously fitted, whether originally genuine or aftermarket.

## Where do I find the part number?
On the old part or an invoice, or send us your VIN.

## Does a VIN confirm fitment automatically?
No. Our team checks it manually before replying.');
INSERT INTO seo_meta(page_key,title_ar,title_en,desc_ar,desc_en) VALUES('home','قطع غيار هيونداي وكيا وقطع غيار كورية في مصر','Hyundai & Kia spare parts in Egypt — Korean car parts','قطع غيار كورية: قطع غيار هيونداي وكيا بالبحث برقم القطعة أو العربية.','Korean car spare parts in Egypt. Search Hyundai OEM parts and Kia OEM parts by number or vehicle.');
INSERT INTO seo_meta(page_key,title_ar,title_en,desc_ar,desc_en) VALUES('catalog','كتالوج قطع الغيار الكورية','Korean spare parts catalog','تصفح قطع غيار هيونداي وكيا حسب القسم والموديل.','Browse Hyundai and Kia spare parts by category and model.');
INSERT INTO seo_meta(page_key,title_ar,title_en,desc_ar,desc_en) VALUES('oem','البحث برقم القطعة الأصلي','OEM part number search','دوّر على قطع غيار هيونداي وكيا برقم القطعة.','Find Hyundai and Kia parts by OEM part number.');
