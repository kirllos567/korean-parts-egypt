-- Reference data and default settings. Run after 01_schema.sql.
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
INSERT INTO settings(key,value) VALUES('store_name_ar','كوريان بارتس إيجيبت');
INSERT INTO settings(key,value) VALUES('store_name_en','KOREAN PARTS EGYPT');
INSERT INTO settings(key,value) VALUES('announcement_ar','أبانوبكو لقطع غيار السيارات — بيع بالجملة للتجار والورش فقط');
INSERT INTO settings(key,value) VALUES('announcement_en','Abanobco Auto Parts: wholesale only, for traders and workshops');
INSERT INTO settings(key,value) VALUES('whatsapp_number','');
INSERT INTO settings(key,value) VALUES('phone','');
INSERT INTO settings(key,value) VALUES('email','');
INSERT INTO settings(key,value) VALUES('address_ar','');
INSERT INTO settings(key,value) VALUES('address_en','');
INSERT INTO settings(key,value) VALUES('hero_title_ar','قطع غيار كورية بالجملة للتجار والورش');
INSERT INTO settings(key,value) VALUES('hero_title_en','Wholesale Korean auto parts for traders and workshops');
INSERT INTO settings(key,value) VALUES('hero_text_ar','قطع أصلية موبيس وقطع كورية بأسعار الجملة. دوّر بالاسم أو برقم القطعة، وحدد الكميات والإجمالي بيظهر لوحده.');
INSERT INTO settings(key,value) VALUES('hero_text_en','Genuine Mobis and Korean parts at wholesale prices. Search by name or part number, set your quantities and see the total.');
INSERT INTO settings(key,value) VALUES('hero_image','');
INSERT INTO settings(key,value) VALUES('bank_details','');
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
INSERT INTO settings (key, value) VALUES ('max_order_qty', '20') ON CONFLICT (key) DO NOTHING;
INSERT INTO pages (slug, title_ar, title_en, body_ar, body_en) VALUES ('payment', 'طرق الدفع', 'Payment information',
 E'طرق الدفع المتاحة بتظهر لك في صفحة إتمام الطلب. الطلب مش بيتسجل إنه مدفوع غير لما الدفع يتأكد.\n\nمش بنخزن بيانات الكروت البنكية.',
 E'The payment methods available to you are shown at checkout. An order is marked as paid only after the payment is confirmed.\n\nWe do not store card details.')
ON CONFLICT (slug) DO NOTHING;
insert into categories(slug,name_en,name_ar,sort) values('uncategorized','Not yet sorted','لسه بيتصنف',99);
insert into settings(key,value) values('default_shipping_fee','') on conflict do nothing;
insert into settings(key,value) values('prices_published','') on conflict do nothing;

update pages SET
  body_ar = replace(body_ar, 'بنكتب على كل منتج نوعه (أصلي OEM أو تجاري) وحالته (جديد أو مستعمل أو مجدد) والشركة المصنّعة.', 'بنكتب على المنتج الشركة المصنّعة، ونوعه (أصلي OEM أو تجاري) وحالته لما نكون متأكدين منهم.'),
  body_en = replace(body_en, 'Every product states whether it is genuine OEM or aftermarket, its condition (new, used or refurbished) and its manufacturer.', 'Products show their manufacturer, and whether they are genuine OEM or aftermarket and their condition where we have confirmed it.')
WHERE slug = 'about';
