import uuid
import os
import base64
import re
import datetime
import random
import string
from datetime import datetime as dts, timedelta
from dateutil.relativedelta import relativedelta



def generate_unique_name(path):
    def wrapper(instance, filename):
        extension = "." + filename.split('.')[-1]
        filename = str(random.randint(10, 99)) + str(random.randint(10, 99)) + \
            str(random.randint(10, 99)) + \
            str(random.randint(10, 99)) + extension
        return os.path.join(path, filename)
    return wrapper

# def generate_unique_name(path):
#     return path


def dateTimeNow():
    return datetime.datetime.now()


def dateTimeIntNow():
    dt = datetime.datetime.now()
    seq = int(dt.strftime("%Y%m%d%H%M%S"))
    return seq


def addYear(date, year):
    your_date_string = str(date)
    #  your_date_string = "2022-12-27"
    format_string = "%Y-%m-%d"
    datetime_object = dts.strptime(your_date_string, format_string).date()
    new_date = datetime_object + relativedelta(years=year)
    return new_date


def addDay(days_quantity, year, month, day):
    date1 = dts(year, month, day)
    date2 = date1 + timedelta(days=days_quantity)
    # print (date2)
    return date2.strftime("%d/%m/%Y")


def number_format_comma(value):
    numbers = "{:,}".format(value)
    return numbers


def dmytoymd(date):
    # 2022-03-31
    x = date.split('/')
    day = x[0]
    month = x[1]
    year = x[2]
    format_data = year + '-' + month + '-' + day
    return format_data


def ymdtodmy(date):
    # 31/02/2022
    x = date.split('-')
    year = x[0]
    month = twoDigit(x[1])
    day = x[2]
    format_data = day + '/' + month + '/' + year
    return format_data


def ymdtodmy_new(date):
    # 31/02/2022
    x = date.split('-')
    year = x[0]
    month = x[1]
    day = x[2]
    format_data = day + '/' + month + '/' + year
    return format_data



def format_daterange(value: str):
    format_replace = value.replace(" ", "")
    date = format_replace.split('-')
    start_date = date[0].split('/')
    end_date = date[1].split('/')
    day_start = start_date[0]
    month_start = start_date[1]
    year_start = start_date[2]
    result_start_date = year_start + '-' + month_start + '-' + day_start

    day_end = end_date[0]
    month_end = end_date[1]
    year_end = end_date[2]
    result_end_date = year_end + '-' + month_end + '-' + day_end

    return (result_start_date, result_end_date)

def format_daterange_new(value: str):
    format_replace = value.replace(" ", "")
    date = format_replace.split('-')
    start_date = date[0].split('/')
    end_date = date[1].split('/')
    day_start = start_date[0]
    month_start = start_date[1]
    year_start = start_date[2]
    result_start_date =  day_start  + '/' + month_start + '/' + year_start

    day_end = end_date[0]
    month_end = end_date[1]
    year_end = end_date[2]
    result_end_date = day_end + '/' + month_end + '/' + year_end

    return (result_start_date, result_end_date)


def lastDateOfmonth(year, month, day):
    # initializing date
    test_date = datetime.datetime(year, month, day)
    # printing original date
    # print("The original date is : " + str(test_date))
    # getting next month
    # using replace to get to last day + offset
    # to reach next month
    nxt_mnth = test_date.replace(day=28) + datetime.timedelta(days=4)
    # subtracting the days from next month date to
    # get last date of current Month
    res = nxt_mnth - datetime.timedelta(days=nxt_mnth.day)
    # printing result
    # print("Last date of month : " + str(res.day))
    return res.day


def ternaryZero(value):
    if value:
        if (int(value)):
            r = 0
        else:
            r = value
    else:
        r = 0
    return r


def generateId():
    generateId = uuid.uuid4().hex[:24]
    return generateId




def base64_string_encode(val):
    sample_string = str(val)
    sample_string_bytes = sample_string.encode("ascii")

    base64_bytes = base64.b64encode(sample_string_bytes)
    base64_string = base64_bytes.decode("ascii")
    return base64_string


def base64_string_decode(val):
    base64_string = str(val)
    base64_bytes = base64_string.encode("ascii")

    sample_string_bytes = base64.b64decode(base64_bytes)
    sample_string = sample_string_bytes.decode("ascii")
    return sample_string


def urlify(s):
    # Remove all non-word characters (everything except numbers and letters)
    # s = re.sub(r"[^\w\s]", '', s)
    s = re.sub(r'\*(.*?)\*', '', s)
    # Replace all runs of whitespace with a single dash
    s = re.sub(r"\s+", '-', s)

    return s


def chek_image_from_request(requestFile):
    # extesion = os.path.splitext(str(request.FILES['mcf_path']))[1]
    extesion = os.path.splitext(str(requestFile))[1]
    t = extesion.split(".")[-1]  # get file type
    tlower = t.lower()
    if (tlower == "png" or tlower == "jpg" or tlower == "jpeg" or tlower == "gif"):
        return tlower
    return False


def month_fomat(value):
    month_set = int(value)

    if month_set == 1:
        f = "มกราคม"
    elif month_set == 2:
        f = "กุมภาพันธ์"
    elif month_set == 3:
        f = "มีนาคม"
    elif month_set == 4:
        f = "เมษายน"
    elif month_set == 5:
        f = "พฤษภาคม"
    elif month_set == 6:
        f = "มิถุนายน"
    elif month_set == 7:
        f = "กรกฎาคม"
    elif month_set == 8:
        f = "สิงหาคม"
    elif month_set == 9:
        f = "กันยายน"
    elif month_set == 10:
        f = "ตุลาคม"
    elif month_set == 11:
        f = "พฤศจิกายน"
    elif month_set == 12:
        f = "ธันวาคม"
    return f


def get_previous_month(month, year):
    if month == 1:
        prev_month = 12
        prev_year = year - 1
    else:
        prev_month = month - 1
        
    return prev_month


def get_previous_year(month, year):
    if month == 1:
        prev_month = 12
        prev_year = year - 1
    else:
        prev_month = month - 1
        prev_year = year
    return prev_year


def treeDigit(value):
    number = int(value)
    if number >= 100:
        r = value
    elif number <= 99 and number >= 10:
        r = "0" + str(value)
    elif number <= 9:
        r = "00" + str(value)
    else:
        r = "000"
    return str(r)


def twoDigit(value):
    number = int(value)
    if number >= 10:
        r = value
    elif number <= 9:
        r = "0" + str(value)
    else:
        r = "00"
    return str(r)


# prefix เลขบิล: เงินสด = TZ, เครดิต = CREDIT_DOC_PREFIX (เปลี่ยนตรงนี้ที่เดียว)
# ตอนนี้เครดิตใช้ TZ เหมือนเงินสด -> รันเลขต่อกันในชุดเดียว
CASH_DOC_PREFIX = "TZ"
CREDIT_DOC_PREFIX = "TZ"


def gen_rp_doc_number(pay_type):
    """สร้างเลขบิล register_payment แยกเลขรันตาม prefix ต่อเดือน เช่น TZ69/11/012
    ใช้เลขสูงสุดที่มีอยู่ + 1 (ไม่ใช้ count) กันเลขซ้ำกับบิลเก่าที่เคยรันร่วมกัน"""
    from datetime import date
    from .models import register_payment
    today = date.today()
    prefix = CREDIT_DOC_PREFIX if str(pay_type) == '2' else CASH_DOC_PREFIX
    head = f"{prefix}{str(today.year + 543)[2:4]}/{twoDigit(today.month)}/"
    last = 0
    for doc in register_payment.objects.filter(rp_doc_number__startswith=head).values_list('rp_doc_number', flat=True):
        tail = doc[len(head):]
        if tail.isdigit():
            last = max(last, int(tail))
    return head + treeDigit(last + 1)


def creator_missing_com_bills(user_id):
    """บิลเงินสดเดือนนี้ที่ user เป็นคนเปิดบิล (register_payment.user_create) แต่ยังกำหนดค่าคอมไม่ครบ
      - ยังไม่เลือกประเภทค่าคอม (commit_head = 0) หรือ
      - เลือกแล้วแต่ยังไม่กำหนดพนักงานขาย (fact_commission status N, user_id ว่าง)
    ไม่นับบิลที่ขายไม่สำเร็จ (close_the_sale = 2) และหลักสูตรที่ตั้งว่าไม่มีค่าคอม (course.has_commission = 0)
    -> ใช้ล็อคเว็บ (ComLockMiddleware)"""
    from datetime import date
    from .models import register_payment, fact_commission
    today = date.today()
    bills = list(register_payment.objects.select_related('register').filter(
        user_create=user_id, active=1, status_bill='Y',
        register__pay_type=1, register__status='Y',
        crt_date__year=today.year, crt_date__month=today.month,
    ).exclude(register__close_the_sale=2).exclude(
        register__course__has_commission=0,  # หลักสูตรที่ตั้งว่าไม่มีค่าคอม ไม่ต้องกำหนด
    ).order_by('crt_date'))
    if not bills:
        return []
    no_user = set(fact_commission.objects.filter(
        register_id__in={b.register_id.hex for b in bills}, status='N', user_id__isnull=True,
    ).values_list('register_id', flat=True))
    return [b for b in bills if b.commit_head == 0 or b.register_id.hex in no_user]


def generateShortId():
    # choose from all lowercase letter
    length = 3
    letters = string.ascii_lowercase
    result_str = ''.join(random.choice(letters) for i in range(length))
    ranNumber = random.randint(0, 999)
    return str(result_str) + str("{:03d}".format(ranNumber))

def last_day_of_month(any_day):
    # The day 28 exists in every month. 4 days later, it's always next month
    next_month = any_day.replace(day=28) + datetime.timedelta(days=4)
    # subtracting the number of the current day brings us back one month
    return next_month - datetime.timedelta(days=next_month.day)

def checkpermi(cleaned_path,cm_id):
    from app.models import category_program_permission
    checkper = category_program_permission.objects.filter(cm_id=cm_id,page_route=cleaned_path).count()
    
    checkpa = 0
    if checkper == 1:
        checkpa = 1

  
    return checkpa


# ---------- สิทธิ์เปิดการขาย ----------
# ตั้งในหน้าสิทธิ์กลุ่มผู้ใช้ (user/category) กลุ่ม "เปิดการขาย" -> เก็บใน category_program_permission
SALE_PERM_EVENT = 'sale/event'      # หน้า / , /register/...
SALE_PERM_NOEVENT = 'sale/noevent'  # หน้า /salesnotevent/...
SALE_DASHBOARD_URL = '/my-sales'    # คนที่ไม่มีสิทธิ์เปิดขาย ให้ไปหน้านี้แทน
SALE_ADMIN_GROUP_NAME = 'ผู้ดูแลระบบ'  # กลุ่มผู้ใช้ที่ถือเป็น admin
# เลือกรายคนได้ที่หน้า /settings/sale-permission/ -> เก็บใน django auth Group (ไม่ต้องมีตารางใหม่)
SALE_USER_GROUPS = {
    SALE_PERM_EVENT: 'Sale Permission Event',
    SALE_PERM_NOEVENT: 'Sale Permission NoEvent',
}


def is_sale_admin(user):
    """admin = is_staff หรืออยู่กลุ่มผู้ใช้ "ผู้ดูแลระบบ" (user_detail.cm)"""
    if user is None or not user.is_authenticated:
        return False
    if user.is_staff:
        return True
    from app.models import user_detail
    return user_detail.objects.filter(user_id=user.id, cm__cm_name=SALE_ADMIN_GROUP_NAME).exists()


def user_sale_perms(request):
    """คืน set ของสิทธิ์เปิดการขายที่ user มี (cache ไว้ใน request ไม่ query ซ้ำ)"""
    cached = getattr(request, '_sale_perms', None)
    if cached is not None:
        return cached
    perms = set()
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated:
        from app.models import category_program_permission, user_detail
        detail = user_detail.objects.filter(user_id=user.id).select_related('cm').first()
        cm_id = detail.cm_id if detail else None
        # admin (is_staff หรือกลุ่ม "ผู้ดูแลระบบ" เหมือน internal_memo) เปิดการขายได้ทุกแบบเสมอ ไม่ต้องติ๊กสิทธิ์
        if user.is_staff or (detail and detail.cm and detail.cm.cm_name == SALE_ADMIN_GROUP_NAME):
            perms = {SALE_PERM_EVENT, SALE_PERM_NOEVENT}
        else:
            # 1) สิทธิ์ตามกลุ่มผู้ใช้ (ติ๊กในหน้าสิทธิ์กลุ่ม)
            if cm_id:
                perms = set(category_program_permission.objects.filter(
                    cm_id=cm_id, page_route__in=(SALE_PERM_EVENT, SALE_PERM_NOEVENT),
                ).values_list('page_route', flat=True))
            # 2) สิทธิ์รายคน (เลือกในหน้า /settings/sale-permission/)
            user_groups = set(user.groups.filter(
                name__in=SALE_USER_GROUPS.values()).values_list('name', flat=True))
            perms |= {perm for perm, name in SALE_USER_GROUPS.items() if name in user_groups}
    request._sale_perms = perms
    return perms


def require_sale_perm(perm, redirect_dashboard=False):
    """decorator กันหน้า/ปุ่มเปิดการขาย สำหรับคนที่ไม่มีสิทธิ์
    redirect_dashboard=True -> พาไปหน้าสรุปยอดขายของตัวเอง (ใช้กับหน้าแรก /) ไม่งั้นตอบ 403"""
    from functools import wraps

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            from django.shortcuts import redirect, render
            from django.http import JsonResponse
            if not request.user.is_authenticated:
                return redirect('/login')
            if perm in user_sale_perms(request):
                return view(request, *args, **kwargs)
            if redirect_dashboard:
                return redirect(SALE_DASHBOARD_URL)
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'status': 'forbidden', 'message': 'คุณไม่มีสิทธิ์เปิดการขาย'}, status=403)
            return render(request, '403.html', status=403)
        return wrapper
    return decorator
