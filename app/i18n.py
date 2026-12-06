"""Translation catalogue: key | Egyptian Arabic | English. Admins can override any key."""
LANGS = ("ar", "en")

_CATALOG = """
home|الرئيسية|Home
catalog|الكتالوج|Catalog
vehicle_finder|دوّر بعربيتك|Find by vehicle
oem_search|بحث برقم القطعة|OEM number search
vin_request|ابعت رقم الشاسيه|VIN request
wholesale|الجملة|Wholesale
track_order|تتبع طلبك|Track order
contact|اتصل بينا|Contact us
account|حسابي|Account
login|تسجيل الدخول|Log in
logout|خروج|Log out
register|حساب جديد|Create account
cart|السلة|Cart
wishlist|المفضلة|Wishlist
admin|لوحة التحكم|Admin
menu|القايمة|Menu
skip|روح للمحتوى|Skip to content
search|بحث|Search
search_ph|اسم القطعة أو رقمها…|Part name or number…
oem_ph|مثال: 26300-35505|e.g. 26300-35505
oem_number|رقم القطعة (OEM)|OEM number
oem_help|اكتب الرقم بمسافات أو شرط أو من غيرهم، هنفهمه.|Type it with or without spaces or hyphens.
oem_results|نتايج رقم القطعة|Results for part number
oem_none|مفيش قطعة مسجلة بالرقم ده. ابعتلنا طلب ونشوفهالك.|No part is listed under this number. Send a request and we will look for it.
oem_short|اكتب 4 حروف أو أرقام على الأقل.|Enter at least 4 characters.
request_part|اطلب القطعة|Request this part
alt_numbers|أرقام بديلة متراجعة|Verified alternative numbers
kind_primary|الرقم الأساسي|Primary
kind_alternative|بديل|Alternative
kind_supersedes|بيحل محل|Supersedes
kind_superseded_by|اتبدل بـ|Superseded by
brand|الماركة|Brand
model|الموديل|Model
year|سنة الصنع|Year
generation|الجيل|Generation
engine|سعة / نوع الموتور|Engine
fuel|نوع الوقود|Fuel
transmission|الفتيس|Transmission
choose|اختار…|Choose…
any|أي|Any
show_parts|اعرض القطع|Show parts
save_vehicle|احفظ العربية في حسابي|Save to my vehicles
saved_vehicles|عربياتي|My vehicles
fitment_note|بنعرض بس القطع اللي توافقها متراجع مع العربية دي.|Only parts with verified fitment for this vehicle are shown.
fitment_none|لسه مفيش قطع بتوافق متراجع للعربية دي. ابعت رقم الشاسيه ونراجعلك.|No parts have verified fitment for this vehicle yet. Send your VIN and we will check.
no_vehicle_data|بيانات المواتير للموديل ده لسه متضافتش. ابعتلنا طلب.|Engine data for this model has not been added yet. Send us a request.
petrol|بنزين|Petrol
diesel|ديزل|Diesel
lpg|غاز LPG|LPG
cng|غاز طبيعي|CNG
hybrid|هايبرد|Hybrid
electric|كهربا|Electric
manual|مانيوال|Manual
automatic|أوتوماتيك|Automatic
cvt|CVT|CVT
dct|DCT|DCT
category|القسم|Category
all_categories|كل الأقسام|All categories
price|السعر|Price
price_from|من|Min
price_to|إلى|Max
condition|الحالة|Condition
new|جديد|New
used|مستعمل|Used
refurbished|مجدد|Refurbished
authenticity|النوع|Type
genuine_oem|أصلي OEM|Genuine OEM
aftermarket|تجاري (مش أصلي)|Aftermarket
product_type|نوع المنتج|Product type
part|قطعة غيار|Spare part
accessory|إكسسوار|Accessory
maintenance|صيانة|Maintenance
availability|التوفر|Availability
in_stock|متوفر|In stock
low_stock|الكمية قليلة|Low stock
out_of_stock|غير متوفر حاليًا|Out of stock
in_stock_only|المتوفر بس|In stock only
sort|ترتيب|Sort
sort_newest|الأحدث|Newest
sort_popular|الأكثر مبيعًا|Most popular
sort_price_asc|السعر: من الأقل|Price: low to high
sort_price_desc|السعر: من الأعلى|Price: high to low
filters|الفلاتر|Filters
apply|طبّق|Apply
clear|امسح|Clear
results|نتيجة|results
no_results|مفيش نتايج بالاختيارات دي.|Nothing matches these filters.
prev|السابق|Previous
next|التالي|Next
page|صفحة|Page
manufacturer|الشركة المصنّعة|Manufacturer
origin|بلد المنشأ|Country of origin
not_stated|غير محدد|Not stated
description|الوصف|Description
compatibility|العربيات المتوافقة|Compatible vehicles
compat_none|مفيش توافق متراجع مسجل للقطعة دي. اطلب تأكيد قبل الشراء.|No verified fitment is recorded for this part. Ask for confirmation before buying.
shipping_info|الشحن|Shipping
shipping_default|مصاريف ومدة الشحن حسب المحافظة.|Cost and delivery time depend on your governorate.
warranty|الضمان|Warranty
warranty_none|مفيش ضمان مذكور للمنتج ده.|No warranty is stated for this product.
stock_qty|الكمية المتاحة|Available quantity
sku|الكود|Product code
related|منتجات مشابهة|Related products
add_cart|أضف للسلة|Add to cart
buy_now|اشتري دلوقتي|Buy now
add_wishlist|أضف للمفضلة|Add to wishlist
ask_whatsapp|اسأل على واتساب|Ask on WhatsApp
confirm_fit|اطلب تأكيد التوافق|Request fitment check
sample_badge|منتج تجريبي|Sample product
sample_note|ده منتج تجريبي للاختبار فقط — البيانات والرقم والتوافق مش حقيقيين.|Sample product for testing only. Its data, number and fitment are not real.
wholesale_price|سعر الجملة|Wholesale price
quantity|الكمية|Quantity
reviews|آراء العملاء|Customer reviews
no_reviews|لسه مفيش تقييمات.|No reviews yet.
write_review|اكتب تقييمك|Write a review
rating|التقييم|Rating
review_rule|التقييم متاح للي استلم المنتج، وبيتنشر بعد المراجعة.|Reviews are open to customers who received the product and appear after moderation.
review_sent|شكرًا! تقييمك هيظهر بعد المراجعة.|Thank you. Your review will appear after moderation.
submit|ابعت|Submit
save|احفظ|Save
delete|امسح|Delete
edit|تعديل|Edit
add|إضافة|Add
cancel|إلغاء|Cancel
view|عرض|View
view_all|شوف الكل|View all
remove|شيل|Remove
update|تحديث|Update
cart_empty|السلة فاضية.|Your cart is empty.
subtotal|المجموع|Subtotal
discount|الخصم|Discount
coupon|كود الخصم|Discount code
coupon_bad|الكود مش صالح أو شروطه مش مستوفاة.|This code is not valid or its conditions are not met.
coupon_ok|اتطبق كود الخصم.|Discount code applied.
shipping_fee|مصاريف الشحن|Shipping
shipping_tbc|هتتأكد معاك|To be confirmed
total|الإجمالي|Total
total_before_ship|الإجمالي قبل الشحن|Total before shipping
checkout|إتمام الطلب|Checkout
added_cart|اتضافت للسلة.|Added to cart.
qty_limited|الكمية اتعدلت للحد الأقصى المسموح للطلب الواحد.|The quantity was reduced to the maximum allowed per order.
full_name|الاسم بالكامل|Full name
phone|رقم الموبايل|Mobile number
whatsapp|رقم الواتساب|WhatsApp number
email|الإيميل|Email
email_optional|الإيميل (اختياري)|Email (optional)
password|كلمة السر|Password
password_new|كلمة السر الجديدة|New password
password_hint|10 حروف على الأقل.|At least 10 characters.
governorate|المحافظة|Governorate
city|المدينة / المنطقة|City / area
address|العنوان بالتفصيل|Street address
notes|ملاحظات|Notes
payment_method|طريقة الدفع|Payment method
order_summary|ملخص الطلب|Order summary
place_order|أكّد الطلب|Place order
no_payment_methods|مفيش طريقة دفع متاحة حاليًا. كلمنا.|No payment method is available right now. Please contact us.
online_needs_fee|الدفع أونلاين مش متاح لمحافظتك لحد ما نحدد مصاريف الشحن. اختار طريقة تانية.|Online payment is unavailable for your governorate until its shipping fee is set. Choose another method.
order_received|استلمنا طلبك|We received your order
order_received_text|احتفظ برقم الطلب. هنتواصل معاك للتأكيد.|Keep your order number. We will contact you to confirm.
order_number|رقم الطلب|Order number
pay_now|ادفع دلوقتي|Pay now
payment_start_failed|مقدرناش نفتح صفحة الدفع. طلبك محفوظ وتقدر تحاول تاني.|We could not open the payment page. Your order is saved and you can retry.
payment_return|رجعت من صفحة الدفع. حالة الدفع بتتحدث بس لما ييجي تأكيد من Paymob.|You are back from the payment page. Status changes only once Paymob confirms it.
status|الحالة|Status
payment_status|حالة الدفع|Payment status
unpaid|لسه متدفعش|Unpaid
paid|مدفوع|Paid
failed|الدفع فشل|Failed
refunded|المبلغ اترد|Refunded
pending|في الانتظار|Pending
confirmed|اتأكد|Confirmed
awaiting_payment|مستني الدفع|Awaiting payment
processing|بيتراجع|Processing
preparing|بيتجهز للشحن|Preparing shipment
shipped|اتشحن|Shipped
delivered|اتسلم|Delivered
cancelled|ملغي|Cancelled
returned|مرتجع|Returned
carrier|شركة الشحن|Carrier
tracking_number|رقم التتبع|Tracking number
tracking_url|لينك التتبع|Tracking link
history|سجل الطلب|Order history
items|المنتجات|Items
date|التاريخ|Date
track_help|اكتب رقم الطلب ورقم الموبايل اللي طلبت بيه.|Enter your order number and the mobile number used for it.
not_found_order|مفيش طلب بالبيانات دي.|No order matches these details.
my_orders|طلباتي|My orders
no_orders|لسه معملتش طلبات.|You have no orders yet.
profile|بياناتي|Profile
addresses|عناويني|Addresses
address_label|اسم العنوان (البيت، الورشة…)|Label (home, workshop…)
my_requests|طلبات المراجعة والأسعار|My requests and quotes
forgot|نسيت كلمة السر؟|Forgot your password?
reset_password|تغيير كلمة السر|Reset password
reset_sent|لو الإيميل مسجل عندنا، هيوصلك لينك لتغيير كلمة السر.|If that email is registered, a reset link has been sent.
reset_unavailable|خدمة الإيميل لسه متفعلتش. كلمنا عشان نساعدك.|Email delivery is not configured yet. Contact us for help.
reset_bad|اللينك ده منتهي أو غلط.|This link is invalid or has expired.
password_changed|كلمة السر اتغيرت. سجل دخولك.|Password changed. Please log in.
bad_login|الإيميل أو كلمة السر غلط.|Wrong email or password.
email_taken|الإيميل ده مسجل قبل كده.|This email is already registered.
saved_ok|اتحفظ.|Saved.
deleted_ok|اتمسح.|Deleted.
too_many|محاولات كتير. استنى شوية وجرب تاني.|Too many attempts. Please wait and try again.
err_required|فيه بيانات ناقصة.|Some required fields are missing.
err_phone|اكتب رقم موبايل مصري صحيح (01xxxxxxxxx).|Enter a valid Egyptian mobile number (01xxxxxxxxx).
err_email|الإيميل مش مكتوب صح.|Enter a valid email address.
err_password|كلمة السر لازم تكون 10 حروف على الأقل.|Password must be at least 10 characters.
err_vin|رقم الشاسيه لازم يكون 17 حرف ورقم، من غير I أو O أو Q.|A VIN has 17 characters and never contains I, O or Q.
err_file|الملف مرفوض. المسموح صور JPG/PNG/WEBP أو PDF لحد 5 ميجا.|File rejected. Allowed: JPG, PNG, WEBP or PDF up to 5 MB.
err_value|فيه قيمة مش صحيحة أو متكررة.|A value is invalid or already in use.
err_in_use|مينفعش يتمسح لأنه مستخدم في بيانات تانية.|It cannot be deleted because other records use it.
err_400|الطلب مش صحيح. حدّث الصفحة وجرب تاني.|Bad request. Refresh the page and try again.
err_403|مش مسموحلك تدخل الصفحة دي.|You do not have access to this page.
err_404|الصفحة مش موجودة.|Page not found.
err_413|حجم الملفات كبير.|Upload is too large.
err_500|حصلت مشكلة عندنا. جرب تاني.|Something went wrong on our side. Please try again.
back_home|ارجع للرئيسية|Back to home
vin|رقم الشاسيه (VIN)|VIN
vin_optional|رقم الشاسيه 17 خانة (لو موجود)|17-character VIN (if available)
vin_disclaimer|فحص شكل الرقم مش معناه إن العربية اتأكدت. فريقنا بيراجع الطلب يدوي، ومش متصلين بقاعدة بيانات هيونداي أو كيا الرسمية.|A valid format does not verify the vehicle. Our team checks each request manually; we are not connected to Hyundai or Kia official databases.
engine_info|بيانات الموتور|Engine details
part_needed|القطعة المطلوبة|Part required
part_number_known|رقم القطعة لو تعرفه|Part number, if known
attachments|صور أو ملفات (لحد 4)|Photos or files (up to 4)
request_sent|طلبك وصل. رقمه|Your request was received. Reference
send_on_whatsapp|ابعت الملخص على واتساب|Send summary on WhatsApp
request_kind_vin|مراجعة بالشاسيه|VIN lookup
request_kind_part|طلب قطعة|Part request
request_kind_compatibility|تأكيد توافق|Fitment check
request_kind_quote|طلب عرض سعر|Quotation request
request_kind_bulk|طلب جملة|Bulk order list
request_kind_delivery|استفسار توصيل|Delivery question
request_status_new|جديد|New
request_status_checking|بيتراجع|Checking
request_status_quoted|اتبعت عرض سعر|Quoted
request_status_closed|مقفول|Closed
request_type|نوع الطلب|Request type
reply|الرد|Reply
quotation|عرض سعر|Quotation
quote_sent|اتبعت|Sent
quote_accepted|اتقبل|Accepted
quote_declined|اترفض|Declined
valid_until|ساري لحد|Valid until
accept|موافق|Accept
decline|رفض|Decline
quote_expired|عرض السعر ده انتهت صلاحيته.|This quotation has expired.
ws_title|حساب جملة للورش والتجار|Wholesale accounts for workshops and traders
ws_text|لو عندك ورشة أو جراج أو محل قطع غيار، قدّم على حساب جملة وابعت قايمة أرقام القطع وخد عرض سعر.|Garages, mechanics and retailers can apply for a wholesale account, send part-number lists and request quotations.
ws_apply|قدّم على حساب جملة|Apply for a wholesale account
ws_login_first|لازم تعمل حساب أو تسجل دخول الأول.|Please create an account or log in first.
business_name|اسم النشاط|Business name
business_type|نوع النشاط|Business type
workshop|ورشة|Workshop
garage|جراج / مركز خدمة|Garage / service centre
mechanic|ميكانيكي|Mechanic
retailer|محل قطع غيار|Parts retailer
fleet|أسطول عربيات|Fleet
other|حاجة تانية|Other
tax_id|السجل التجاري / البطاقة الضريبية (اختياري)|Commercial register / tax card (optional)
documents|مستندات النشاط|Business documents
ws_status|حالة طلب الجملة|Wholesale application
approved|اتقبل|Approved
rejected|اترفض|Rejected
bulk_title|قايمة أرقام قطع|Bulk part-number list
bulk_help|سطر لكل قطعة: الرقم ثم الكمية.|One part per line: number then quantity.
sales_whatsapp|كلم مبيعات الجملة|Contact wholesale sales
newsletter|النشرة البريدية|Newsletter
newsletter_text|اعرف أول ما قطع جديدة توصل.|Hear about new arrivals.
subscribe|اشترك|Subscribe
subscribed|تم الاشتراك.|You are subscribed.
message|رسالتك|Your message
message_sent|رسالتك وصلت.|Your message was received.
shop_brands|تسوّق حسب الماركة|Shop by brand
popular_models|موديلات مشهورة|Popular models
categories|أقسام قطع الغيار|Part categories
bestsellers|الأكثر مبيعًا|Best sellers
new_arrivals|أحدث المنتجات|Latest products
genuine_title|قطع أصلية OEM|Genuine OEM parts
genuine_text|من الشركة المصنّعة للعربية أو موردها المعتمد.|From the vehicle maker or its authorised supplier.
aftermarket_title|قطع تجارية (Aftermarket)|Aftermarket parts
aftermarket_text|من مصنعين مستقلين، ومكتوب عليها اسم المصنع.|From independent makers, always labelled with the manufacturer.
how_title|إزاي تطلب|How ordering works
how_1|دوّر|Find
how_1t|برقم القطعة أو بعربيتك.|By part number or vehicle.
how_2|اتأكد|Check
how_2t|ابعت رقم الشاسيه لو مش متأكد.|Send your VIN if unsure.
how_3|اطلب|Order
how_3t|اختار طريقة الدفع والعنوان.|Pick payment and address.
how_4|استلم|Receive
how_4t|تابع الشحنة برقم الطلب.|Track it with your order number.
trust_title|ليه تثق فينا|Why shop with us
trust_1|وضوح النوع|Clear labelling
trust_1t|النوع والحالة بيتكتبوا لما نكون متأكدين منهم. لو مش مكتوبين، اسألنا.|Type and condition are shown when confirmed. If they are not shown, ask us.
trust_2|توافق متراجع بس|Verified fitment only
trust_2t|مش بنفترض إن القطعة تركب من اسم الموديل.|We never assume fit from a model name.
trust_3|مراجعة بشرية|Human checks
trust_3t|فريق بيراجع رقم الشاسيه والطلب قبل ما يرد.|A person reviews VIN requests before replying.
trust_4|دفع من غير ادعاءات|Honest payment status
trust_4t|الطلب مبيتسجلش مدفوع غير بعد تأكيد حقيقي.|Orders are marked paid only after real confirmation.
wa_title|محتاج مساعدة؟|Need help?
wa_text|كلمنا برقم القطعة أو رقم الشاسيه.|Message us with a part number or VIN.
wa_generic|أهلاً، عندي استفسار.|Hello, I have a question.
wa_product|أهلاً، عايز أسأل عن المنتج ده|Hello, I want to ask about this product
wa_availability|هل القطعة متوفرة؟|Is this part available?
wa_delivery|عايز أسأل عن التوصيل|I have a delivery question
wa_quote|عايز عرض سعر|I would like a quotation
wa_vin|طلب مراجعة بالشاسيه|VIN request
wa_order|استفسار عن طلب|Question about order
wa_wholesale|استفسار جملة|Wholesale enquiry
information|معلومات|Information
shop|تسوق|Shop
rights|كل الحقوق محفوظة|All rights reserved
independent|متجر مستقل. أسماء الماركات للتعريف بالتوافق فقط.|Independent store. Brand names only describe compatibility.
currency|العملة|Currency
currency_note|الأسعار التقريبية للعرض بس، والطلب بيتحاسب بالجنيه المصري.|Converted prices are indicative; orders are charged in EGP.
yes|أيوه|Yes
no|لا|No
dashboard|نظرة عامة|Overview
products|المنتجات|Products
vehicles|قاعدة العربيات|Vehicle database
oem|أرقام القطع|OEM numbers
inventory|المخزون|Inventory
orders|الطلبات|Orders
customers|العملاء|Customers
requests|طلبات الشاسيه|VIN requests
quotations|عروض الأسعار|Quotations
coupons|أكواد الخصم|Discount codes
shipping|إعدادات الشحن|Shipping settings
payments|إعدادات الدفع|Payment settings
content|محتوى الموقع|Website content
translations|الترجمات|Translations
seo|إعدادات SEO|SEO settings
roles|الأدوار والصلاحيات|Roles and permissions
settings|إعدادات النشاط|Business settings
import_csv|استيراد CSV|Import CSV
export_csv|تصدير CSV|Export CSV
download_template|نزّل نموذج CSV|Download CSV template
import_done|الاستيراد خلص|Import finished
import_help|لو فيه أي صف غلط، مفيش حاجة بتتحفظ. خانة المخزون الفاضية بتسيب الكمية زي ما هي، وأي رقم فيها بيستبدل الكمية الحالية.|If any row has an error, nothing is saved. A blank stock cell leaves the quantity unchanged; a number replaces the current quantity.
created|اتضاف|Created
updated|اتعدل|Updated
errors|أخطاء|Errors
sales_paid|مبيعات مدفوعة|Paid sales
orders_open|طلبات مفتوحة|Open orders
orders_total|كل الطلبات|All orders
requests_new|طلبات مراجعة جديدة|New requests
ws_pending|طلبات جملة منتظرة|Pending wholesale
low_stock_items|منتجات كميتها قليلة|Low-stock products
setup_warnings|حاجات ناقصة قبل التشغيل|Setup still needed
warn_whatsapp|رقم الواتساب مش متحدد.|WhatsApp number is not set.
warn_shipping|فيه محافظات من غير مصاريف شحن.|Some governorates have no shipping fee.
warn_smtp|الإيميل (SMTP) مش متفعل.|Email (SMTP) is not configured.
warn_paymob|Paymob مش متفعل.|Paymob is not configured.
warn_sample|فيه منتجات تجريبية. امسحها قبل التشغيل.|Sample products exist. Purge them before launch.
active|ظاهر|Active
featured|مميز|Featured
slug|الرابط|Slug
name_ar|الاسم بالعربي|Arabic name
name_en|الاسم بالإنجليزي|English name
desc_ar|الوصف بالعربي|Arabic description
desc_en|الوصف بالإنجليزي|English description
sale_price|سعر بعد الخصم|Sale price
cost|التكلفة|Cost
stock|المخزون|Stock
images|الصور|Images
upload_images|ارفع صور|Upload images
fitment|التوافق|Fitment
verified|متراجع|Verified
source|مصدر المراجعة|Verification source
number|الرقم|Number
kind|النوع|Kind
reason|السبب|Reason
adjust|عدّل الكمية (+/-)|Adjust by (+/-)
mark_paid|سجّل إن المبلغ وصل|Record payment received
mark_refunded|سجّل رد المبلغ|Record refund
payment_ref|مرجع العملية|Payment reference
set_fee|حدد مصاريف الشحن|Set shipping fee
internal_notes|ملاحظات داخلية|Internal notes
amount|المبلغ|Amount
details|التفاصيل|Details
send_quote|ابعت عرض السعر|Send quotation
quote_link|لينك العرض|Quotation link
approve|قبول|Approve
reject|رفض|Reject
role|الدور|Role
customer|عميل|Customer
account_type|نوع الحساب|Account type
retail|قطاعي|Retail
discount_pct|خصم الجملة %|Wholesale discount %
custom_prices|أسعار خاصة|Customer-specific prices
permissions|الصلاحيات|Permissions
enabled|مفعل|Enabled
audit|سجل العمليات|Audit log
page_about|من إحنا|About us
page_shipping|سياسة الشحن|Shipping policy
page_returns|الاسترجاع والاستبدال|Returns and refunds
page_warranty|سياسة الضمان|Warranty
discontinued|اتوقف إنتاجه|Discontinued
archived|مؤرشف|Archived
bulk_discontinued|علم إنه اتوقف|Mark discontinued
bulk_auto_on|شغل النشر التلقائي|Turn automatic publishing on
bulk_auto_off|اقفل النشر التلقائي|Turn automatic publishing off
bulk_archive|أرشفة|Archive
bulk_restore|استرجاع من الأرشيف|Restore
auto_publish|نشر تلقائي لما الكمية تتسجل|Publish automatically when stocked
confirm_archive|أيوه، عايز أأرشف المنتج ده|Yes, archive this product
archive_note|المنتج بيختفي من المتجر ويفضل محفوظ بتاريخه، وتقدر ترجعه.|The product leaves the store, keeps its history and can be restored.
restored_hidden|المنتج رجع وهو مخفي. راجعه وبعدين اظهره.|Restored as hidden. Check it, then show it in the store.
call|اتصال|Call
change|التغيير|Change
stock_after|الكمية بعدها|Quantity after
stock_history|حركة المخزون|Stock history
rename|تغيير الاسم|Rename
manufacturers|الشركات المصنعة|Manufacturers
manufacturers_help|تغيير الاسم بيتطبق على كل منتجات الشركة. لو كتبت اسم موجود هيتدمجوا.|Renaming applies to all of that maker's products. Entering an existing name merges them.
featured_products|منتجات مميزة|Featured products
cant_find|مش لاقي القطعة؟|Can't find your part?
orders_pending|طلبات مستنية|Pending orders
orders_completed|طلبات اتسلمت|Completed orders
out_of_stock_items|منتجات خلصت|Out-of-stock products
export_excel|تصدير Excel|Export Excel
page_payment|طرق الدفع|Payment
restore_rule|الكمية بترجع للمخزون مرة واحدة لما الطلب يتلغي أو يترجع. تسجيل رد الفلوس لوحده مش بيرجع الكمية.|Stock returns once, when an order is cancelled or returned. Recording a refund alone does not return stock.
count_first|سجل الكمية الموجودة الأول.|Enter the counted stock first.
page_privacy|الخصوصية|Privacy
page_terms|الشروط والأحكام|Terms and conditions
page_faq|أسئلة شائعة|FAQ
set_store_name_ar|اسم المتجر (عربي)|Store name (Arabic)
set_store_name_en|اسم المتجر (إنجليزي)|Store name (English)
set_announcement_ar|شريط الإعلان (عربي)|Announcement (Arabic)
set_announcement_en|شريط الإعلان (إنجليزي)|Announcement (English)
set_whatsapp_number|رقم واتساب النشاط (بكود الدولة، مثال 2010…)|Business WhatsApp (with country code, e.g. 2010…)
set_phone|تليفون النشاط|Business phone
set_email|إيميل النشاط|Business email
set_address_ar|العنوان (عربي)|Address (Arabic)
set_address_en|العنوان (إنجليزي)|Address (English)
set_hero_title_ar|العنوان الرئيسي (عربي)|Hero title (Arabic)
set_hero_title_en|العنوان الرئيسي (إنجليزي)|Hero title (English)
set_hero_text_ar|النص الرئيسي (عربي)|Hero text (Arabic)
set_hero_text_en|النص الرئيسي (إنجليزي)|Hero text (English)
set_bank_details|بيانات التحويل البنكي|Bank transfer details
set_hero_image|صورة الواجهة|Hero photograph
year_from|من سنة|Year from
year_to|لحد سنة|Year to
max_uses|أقصى عدد استخدام|Max uses
starts_at|يبدأ من|Starts
ends_at|ينتهي في|Ends
eta_ar|مدة التوصيل (عربي)|Delivery estimate (Arabic)
eta_en|مدة التوصيل (إنجليزي)|Delivery estimate (English)
symbol_ar|الرمز (عربي)|Symbol (Arabic)
symbol_en|الرمز (إنجليزي)|Symbol (English)
egp_rate|الوحدة بكام جنيه|EGP per unit
key|المفتاح|Key
arabic|عربي|Arabic
english|إنجليزي|English
page_key|مفتاح الصفحة|Page key
code|الكود|Code
provider|مزود الخدمة|Provider
percent|نسبة مئوية|Percentage
fixed|مبلغ ثابت|Fixed amount
mail_order|استلمنا طلبك رقم|We received your order
mail_total|الإجمالي بالجنيه|Total in EGP
mail_status|حالة طلبك اتغيرت|Your order status changed
mail_reset|لتغيير كلمة السر افتح اللينك|Open this link to reset your password
mail_quote|عرض السعر جاهز|Your quotation is ready
body|نص التقييم|Review text
price_on_request|اسأل عن السعر|Price on request
view_details|التفاصيل|View details
ask_us|اطلب السعر والتوافر|Ask price & availability
stock_unverified|الكمية لسه ما اتسجلتش|Stock not entered yet
temporarily_out|خلصان مؤقتًا|Temporarily out of stock
unavailable|غير متاح|Unavailable
unverified|لسه ما اتأكدش|Not verified
prices_not_published|الطلب أونلاين لسه ما اتفتحش. ابعتلنا وهنرد عليك بالسعر والتوافر.|Online ordering is not open yet. Send us a request and we will reply with price and availability.
not_orderable|المنتج ده مش متاح للطلب أونلاين دلوقتي.|This product cannot be ordered online right now.
search_names_for|دوّر في أسماء المنتجات على|Search product names for
search_names_note|البحث ده في الاسم بس، مش تأكيد إن القطعة تركب على عربيتك.|This only matches the wording of names. It does not confirm the part fits your car.
code_match_title|مطابق لكود منتج عندنا|Matches one of our product codes
code_match_note|ده كود المنتج الداخلي، مش رقم قطعة أصلي (OEM) متأكدين منه.|This is our internal product code, not a verified OEM part number.
import_inventory|استيراد المخزون|Import Inventory
import_history|سجل الاستيراد|Import history
inventory_import_help|ارفع ملف Excel بنفس أعمدة لستة المخزون. هتشوف معاينة الأول ومفيش حاجة بتتغير غير لما تأكد.|Upload an Excel file with the same columns as your stock list. You see a preview first; nothing changes until you confirm.
import_overwrite|امسح التعديلات اليدوية على الاسم والسعر والنوعية بقيم الملف|Overwrite hand-edited names, prices and manufacturers with the file values
preview|معاينة|Preview
import_report|تقرير الاستيراد|Import report
download_report|تحميل التقرير|Download report
preview_note|دي معاينة بس. لسه مفيش حاجة اتغيرت.|This is only a preview. Nothing has changed yet.
commit_import|نفذ الاستيراد|Commit import
rows_total|إجمالي السطور|Rows
unchanged|بدون تغيير|Unchanged
skipped|متخطي|Skipped
all_rows|كل السطور|All rows
problem_rows|السطور اللي فيها ملاحظات|Rows with notes
row|السطر|Row
result|النتيجة|Result
file|الملف|File
row_create|منتج جديد|New product
row_update|تحديث|Update
row_unchanged|بدون تغيير|Unchanged
row_skip|اتخطى|Skipped
row_error|خطأ|Error
imp_previewed|معاينة|Preview
imp_committed|اتنفذ|Committed
imp_cancelled|اتلغى|Cancelled
imp_bad_file|الملف مش Excel (.xlsx) سليم أو أكبر من 5 ميجا.|The file is not a readable .xlsx workbook, or is over 5 MB.
imp_bad_headers|عناوين الأعمدة غلط. المطلوب: الكود، النوعية، الصنف، سعر البيع. الموجود:|Wrong column headers. Expected: الكود, النوعية, الصنف, سعر البيع. Found:
imp_empty|الملف مفيهوش منتجات.|The file has no product rows.
imp_too_many|عدد السطور أكبر من المسموح:|Too many rows. The limit is:
imp_already_done|الاستيراد ده اتنفذ أو اتلغى قبل كده.|This import was already committed or cancelled.
needs_review|محتاج مراجعة|Needs review
review_translation|راجع الترجمة|Check translation
review_category|راجع القسم|Check category
needs_translation_review|الترجمة محتاجة مراجعة|Translation needs review
needs_category_review|القسم محتاج مراجعة|Category needs review
admin_search|الكود أو الاسم أو النوعية|Code, name or manufacturer
sort_code|الكود|Product code
hidden|مخفي|Hidden
bulk_action|تعديل جماعي|Bulk action
value|القيمة|Value
bulk_category_value|القسم (لتغيير القسم)|Category (for category change)
scope_selected|المحدد|Selected rows
scope_filtered|كل نتايج البحث|All filtered results
review_change|راجع التعديل|Review change
select_all|حدد الكل|Select all
confirm_change|أكد التعديل|Confirm change
confirm|أكد|Confirm
choose_action|اختار نوع التعديل.|Choose a bulk action.
nothing_selected|مفيش منتجات محددة.|No products selected.
bulk_done|اتعدل|Products changed
bulk_price_percent|زود أو قلل السعر بنسبة %|Change price by %
bulk_price_multiply|اضرب السعر في رقم|Multiply price by
bulk_price_set|حدد سعر واحد|Set price to
bulk_discount|خصم بنسبة %|Set discount %
bulk_discount_clear|شيل الخصم|Remove discount
bulk_stock_set|سجل الكمية الموجودة|Set counted quantity
bulk_stock_unverified|امسح الكمية (ترجع غير مسجلة)|Clear stock (back to not entered)
bulk_available|متاح|Available
bulk_set_category|غير القسم|Change category
bulk_reviewed_translation|الترجمة اتراجعت|Mark translation reviewed
bulk_reviewed_category|القسم اتراجع|Mark category reviewed
bulk_show|اظهر في المتجر|Show in store
bulk_hide|اخفي من المتجر|Hide from store
delete_note|الطلبات القديمة بتفضل زي ما هي. لو استوردت نفس الملف تاني المنتج هيرجع.|Past orders are kept. Importing the same file again will recreate the product.
confirm_delete|متأكد إني عايز أمسح المنتج|I want to delete this product
confirm_delete_required|أكد المسح الأول.|Confirm the deletion first.
counted_quantity|الكمية بعد الجرد (سيبها فاضية لو لسه)|Counted quantity (leave empty if not counted)
main_image|الصورة الرئيسية|Main image
make_main|خليها الرئيسية|Make main image
replace|استبدال|Replace
no_images|مفيش صور. المتجر بيعرض شكل محايد لحد ما ترفع صورة حقيقية.|No images. The store shows a neutral placeholder until you upload a real photo.
original_values|القيم الأصلية من الملف|Original values from the file
first_import|أول استيراد|First import
latest_file|آخر ملف|Latest file
price_currency|عملة الأسعار|Price currency
confirm_currency|أؤكد إن الأسعار المسجلة بالجنيه المصري|I confirm the stored prices are in Egyptian pounds
confirm_currency_required|لازم تأكد العملة الأول.|Confirm the currency first.
publish_prices|اعرض الأسعار للعملاء|Publish prices
hide_prices|اخفي الأسعار|Hide prices
prices_are_public|الأسعار ظاهرة للعملاء.|Prices are visible to shoppers.
prices_now_public|الأسعار بقت ظاهرة.|Prices are now public.
other_currency_help|لو الملف بعملة تانية: من المخزون اختار "اضرب السعر في رقم" لكل المنتجات بسعر الصرف، وبعدين أكد.|If the file uses another currency, first use "Multiply price by" on all products with the exchange rate, then confirm.
warn_prices_hidden|الأسعار مخفية عن العملاء والطلب مقفول لحد ما تأكد العملة.|Prices are hidden from shoppers and ordering is closed until you confirm the currency.
products_total|إجمالي المنتجات|Products
stock_uncounted|كميات لسه ما اتسجلتش|Stock not entered
translations_pending|ترجمات للمراجعة|Translations to check
categories_pending|أقسام للمراجعة|Categories to check
low_stock_at|تنبيه لما الكمية توصل|Low-stock alert at
items_unavailable|في منتجات في سلتك ما بقتش متاحة واتشالت.|Some items in your cart are no longer available and were removed.
qty_unavailable|الكمية المطلوبة مش متاحة. قلل الكمية أو كلمنا بخصوص:|The requested quantity is not available. Reduce it or ask us about:
visibility_rule|المنتج بيظهر للعملاء بس لما تسجل له كمية أكبر من صفر، ويكون متاح ومش مخفي. لما الكمية توصل صفر بيختفي لوحده.|A product appears in the store only after you enter a quantity above zero, while it is available and not hidden. At zero it disappears by itself.
counted_now|سجل الكمية|Enter count
save_counts|احفظ الكميات|Save quantities
in_store|ظاهر للعملاء|In store
products_visible|ظاهر في المتجر|Visible in store
max_order_qty|أقصى كمية من المنتج في الطلب الواحد (للعملاء العاديين)|Maximum of one product per order (retail customers)
warn_nothing_visible|المتجر فاضي: سجل الكميات من المخزون عشان المنتجات تظهر.|The store is empty: enter quantities in Inventory so products appear.
status_not_allowed|مينفعش تنقل الطلب للحالة دي.|That status change is not allowed.
"""

STRINGS = {}
for _line in _CATALOG.strip().splitlines():
    _k, _ar, _en = _line.split("|")
    STRINGS[_k] = {"ar": _ar, "en": _en}


def translate(key, lang, overrides=None):
    if overrides:
        value = (overrides.get(key) or {}).get(lang)
        if value:
            return value
    entry = STRINGS.get(key)
    return entry[lang] if entry else key
