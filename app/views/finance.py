from datetime import date
import datetime
import decimal
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import auth
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Value

from django.db.models.functions import TruncMonth
from ..models import category_program_permission, course, course_event,notifications,teacher_income_setting, billing_cycle_setting, user_group, user_detail, teacher,pay_item,compensation,event_register,salesorder,com_income_setting,register_main,location_thai,document,fact_teacher_user,register_payment,condition,conhead,tax_setting,fact_commission,commissionstages,register_payment_items,customers,fact_customer,desciption_bill,fact_signature,add_on,User,student,factbilldes,register_applove,fact_addon,com_head
from ..constant import defaultTitle, thai_months,unitPayChoices
from ..functions import dateTimeNow, last_day_of_month,checkpermi
from ..forms.finance_form import billing_cycle_setting_form
from ..forms.teacher_form import teacherIncomeSettingForm
from decimal import Decimal
from django.http import JsonResponse
from django.db import transaction
import json
import uuid
from django.http import JsonResponse
from django.core import serializers
from django.views.decorators.csrf import csrf_exempt
from django.db.models.functions import Coalesce
from django.utils import timezone
import datetime
from ..functions import dateTimeIntNow, dateTimeNow, dmytoymd, month_fomat,treeDigit, twoDigit, gen_rp_doc_number, creator_missing_com_bills


@login_required(login_url='/login')
def course_event_list(request):
    user_id = request.user.id
    # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values(
        "group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    try:
        m = user_group.objects.get(user=user_id)
    except user_group.DoesNotExist:
        m = None
        return render(request, '404.html')
    month_current = request.GET.get('qmonths', date.today().month)
    year_current = request.GET.get('qyear', date.today().year)
    course_list = course.objects.filter(
        cancelled=1, active=1).order_by("-course_id")
    status = ['W','Y','I']    
    result = course_event.objects.select_related("course").filter(
        cancelled=1, ev_date_start__month=month_current, ev_date_start__year=year_current, module=m.module,status__in=status).order_by("-ev_id")

    te = []

    # result = event_register.objects.select_related("ev").filter(ev__cancelled=1, status__in=status, ev__ev_date_start__month=month_current, ev__ev_date_start__year=year_current, ev__module=m.module)
    # for r in result:  
    #  content = course.objects.get(pk=r.ev.course_id)
    #  saf = register_main.objects.get(pk=r.register_id)
     
     
    #  fs = {'register_id':r.register_id,'course_code':content.course_code,'course_name':content.course_name,'ev_id':r.ev.ev_id,'ev_price':r.ev.ev_price,'ev_date_start':r.ev.ev_date_start,'ev_date_end':r.ev.ev_date_end,'ev_generation':r.ev.ev_generation,'ev_expired_cer_date':r.ev.ev_expired_cer_date,'ev_expired_cer_quantity':r.ev.ev_expired_cer_quantity,'bill':saf.register_number}
        
    #  te.append(fs)  
    
    context = {'title': defaultTitle,  'data': result,
               'course_list': course_list, 'listMenuPermission': objMenu}
            
    return render(request, 'finance/course_event_list.html', context)


@login_required(login_url='/login')
def billing_cycle_setting_form_create(request):
    user_id = request.user.id
    # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values(
        "group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    try:
        m = user_group.objects.get(user=user_id)
    except user_group.DoesNotExist:
        m = None
        return render(request, '404.html')
    if request.method == 'POST':
        form = billing_cycle_setting_form(request.POST)
        if not form.is_valid():
            messages.error(
                request, "ไม่สามารถทำรายการได้ !  ,กรุณาทำรายการใหม่อีกครั้ง ")
        if form.is_valid():
            form.save()
            messages.success(request, "ทำรายการสำเร็จ !")
        return redirect("/billing/setting/form/create")
    data = billing_cycle_setting.objects.filter(module=m.module)
    context = {'title': defaultTitle, 'form': billing_cycle_setting_form(
        initial={'module': m.module}), 'data': data, 'listMenuPermission': objMenu}
    return render(request, 'finance/billing_cycle_setting_form_create.html', context)


@login_required(login_url='/login')
def billing_cycle_setting_form_delete(request):
    id = request.POST['id']
    try:
        instance = billing_cycle_setting.objects.get(pk=id)
    except billing_cycle_setting.DoesNotExist:
        instance = None
        return redirect("/billing/setting/form/create")
    instance.delete()
    messages.success(request, "ทำรายการสำเร็จ !")
    return redirect("/billing/setting/form/create")


@login_required(login_url='/login')
def billing_cycle_result(request):
    user_id = request.user.id
    
    # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values(
        "group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    try:
        m = user_group.objects.get(user=user_id)
    except user_group.DoesNotExist:
        m = None
        return render(request, '404.html')
    # month_current = date.today().month
    year_current = request.GET.get('qyear', date.today().year)
    teacher_current = request.GET.get('qteacher', None)
    day_current = date.today().day

   
    # day_current = 10
    b = billing_cycle_setting.objects.filter(module=m.module)

    start_content = teacher_income_setting.objects.filter(
        ev__module=m.module, tis_end_date__year=year_current,status='I').annotate(month=TruncMonth('tis_start_date'))
    
    start_content = start_content.values('month').annotate(
        order_count=Count('id'), order_sum=Sum('tis_sum')).order_by('-month')
    
    if teacher_current != None and teacher_current != '':
        start_content = start_content.filter(teacher=teacher_current)
    # print(content)
    list_teacher = teacher.objects.filter(
        module=m.module, cancelled=1, active=1)
    obj = []
  
   
  
    for r1 in start_content:
        
        total_month_sum = r1['order_sum']
        defaultdata = r1['month']  # y-m-d
        month = defaultdata.month
        
        get_last_day = last_day_of_month(
            datetime.date(int(year_current), month, 1))
        last_day = get_last_day.day
        
   
        for r2 in b:
            day_start = r2.bcs_start_day
            day_end = r2.bcs_end_day
            tis_group = f"{day_start} - {day_end}"
         
     
            # ถ้าเดือนสุดท้ายน้อยกว่าค่า day_end ที่ตั้งไว้ ให้เอาเดือนสุดท้ายมาตั้งใหม่
            if last_day <= day_end:
                
                day_end = last_day
        
            instance = teacher_income_setting.objects.filter(
                ev__module=m.module,
                active=0,
                tis_start_date__day__gte=day_start,
                tis_end_date__day__lte=day_end,
                tis_end_date__month=month,
                tis_end_date__year=year_current,
                status="S"
            )
            # for a in instance:
            #      print(a.ev_id)
           
            if teacher_current != None and teacher_current != '':
                instance = instance.filter(teacher=teacher_current)
          
            if day_current >= day_end and instance.count() >= 1:
                instance.update(tis_group=tis_group,status='S',
                                upd_date=dateTimeNow())
        obj2 = []
        content = teacher_income_setting.objects.filter(
            ev__module=m.module, active=1, tis_end_date__month=month, tis_end_date__year=year_current,status='S')
        if teacher_current != None and teacher_current != '':
            content = content.filter(teacher=teacher_current)
        group_content = content.values('tis_group').annotate(
            order_count=Count('id'), order_sum=Sum('tis_sum')).order_by('tis_group')

        for r3 in group_content:
            order_sum = r3['order_sum']
            tis_group = r3['tis_group']
            teachers = content.filter(tis_group=tis_group)
            new_data = {'tis_group': tis_group,
                        'order_sum': order_sum, 'teachers': teachers}
            
            obj2.append(new_data)
        final = {'month': thai_months[month-1],
                 'total_month_sum': total_month_sum, 'content': obj2}

        obj.append(final)

    context = {'title': defaultTitle, 'data': obj,
               'listMenuPermission': objMenu, 'list_teacher': list_teacher}
    return render(request, 'finance/billing_cycle_result.html', context)


@login_required(login_url='/login')
def course_teacher_event_set_income_form_create(request, ev_id):
    user_id = request.user.id
    # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values(
        "group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    try:
        m = user_group.objects.get(user=user_id)
    except user_group.DoesNotExist:
        m = None
        return render(request, '404.html')
    module = m.module
    title = defaultTitle
    try:
    
        instance = course_event.objects.get(ev_id=ev_id)
    except course_event.DoesNotExist:
        instance = None
        return redirect("/finance/billing/setting")
    if request.method == 'POST':
        
        pi = request.POST['pi']
        tis_compensation = request.POST['tis_compensation']
        tis_unit = request.POST['tis_unit']
        tis_quantity = request.POST['tis_quantity']
        tis_sum = request.POST['tis_sum']
        teacher_id = request.POST['teacher']
        
        # register = str(request.POST['register_id']).replace('-', '')
        
        if pi == '1' or pi == '2':
         content = teacher_income_setting(
            tis_compensation=tis_compensation,
            tis_unit=tis_unit,
            tis_quantity=tis_quantity,
            tis_sum=tis_sum,
            tis_start_date=instance.ev_date_start,
            tis_end_date=instance.ev_date_end,
            ev_id=ev_id,
            teacher_id=teacher_id,
            pi_id=pi,
            crt_date=dateTimeNow(),
            upd_date=dateTimeNow(),
            status='W',
            register_id='-',
        )
         content.save()
         x = course_event.objects.get(ev_id=ev_id)
         x.status = "W"
         x.save()

        if pi == '3':
         contentx = teacher_income_setting(
            tis_compensation=tis_compensation,
            tis_unit=tis_unit,
            tis_quantity=tis_quantity,
            tis_sum=tis_sum,
            tis_start_date=instance.ev_date_start,
            tis_end_date=instance.ev_date_end,
            ev_id=ev_id,
            teacher_id=teacher_id,
            pi_id=pi,
            crt_date=dateTimeNow(),
            upd_date=dateTimeNow(),
            status='W',
            register_id='-',
            
         )
         contentx.save()
        #  x = event_register.objects.get(register_id=register)
        #  x.status = "W"
        #  x.save()
         tot = 0
         x = course_event.objects.get(ev_id=ev_id)
         x.status = "W"
         x.save()
         totalpeol = teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=pi).count()
    
        if pi == '4':
         contentx = teacher_income_setting(
            tis_compensation=tis_compensation,
            tis_unit=tis_unit,
            tis_quantity=tis_quantity,
            tis_sum=tis_sum,
            tis_start_date=instance.ev_date_start,
            tis_end_date=instance.ev_date_end,
            ev_id=ev_id,
            teacher_id=teacher_id,
            pi_id=pi,
            crt_date=dateTimeNow(),
            upd_date=dateTimeNow(),
            status='W',
            register_id='-',
            
         )
         contentx.save()
        #  x = event_register.objects.get(register_id=register)
        #  x.status = "W"
        #  x.save()
         tot = 0
         x = course_event.objects.get(ev_id=ev_id)
         x.status = "W"
         x.save()
         totalpeol = teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=pi).count()

        if pi == '5':
        
         contentx = teacher_income_setting(
            tis_compensation=tis_compensation,
            tis_unit=tis_unit,
            tis_quantity=tis_quantity,
            tis_sum=tis_sum,
            tis_start_date=instance.ev_date_start,
            tis_end_date=instance.ev_date_end,
            ev_id=ev_id,
            teacher_id=teacher_id,
            pi_id=pi,
            crt_date=dateTimeNow(),
            upd_date=dateTimeNow(),
            status='W',
            register_id='-',
            
         )
         contentx.save()

         tot = 0
         x = course_event.objects.get(ev_id=ev_id)
         x.status = "W"
         x.save()
         totalpeol = teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=pi).count()
           
    
         if totalpeol > 0 :
            bb = 1000 / totalpeol
            teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=pi).update(tis_sum=0,tis_compensation=0)  
        if pi == '6':
         contentx = teacher_income_setting(
            tis_compensation=0,
            tis_unit=tis_unit,
            tis_quantity=tis_quantity,
            tis_sum=0,
            tis_start_date=instance.ev_date_start,
            tis_end_date=instance.ev_date_end,
            ev_id=ev_id,
            teacher_id=teacher_id,
            pi_id=pi,
            crt_date=dateTimeNow(),
            upd_date=dateTimeNow(),
            status='W',
            register_id='-',
         )
         contentx.save()
  
         x = course_event.objects.get(ev_id=ev_id)
         x.status = "W"
         x.save()
         totalpeol = teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=pi).count()
         if totalpeol > 0 :
           bb = 300 / totalpeol
           teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=pi).update(tis_sum=bb,tis_compensation=bb) 





        if pi == '7' or pi == '8':
         content = teacher_income_setting(
            tis_compensation=0,
            tis_unit=tis_unit,
            tis_quantity=tis_quantity,
            tis_sum=0,
            tis_start_date=instance.ev_date_start,
            tis_end_date=instance.ev_date_end,
            ev_id=ev_id,
            teacher_id=teacher_id,
            pi_id=pi,
            crt_date=dateTimeNow(),
            upd_date=dateTimeNow(),
            status='Y',
            register_id='-',
        )
         content.save()
         x = course_event.objects.get(ev_id=ev_id)
         x.status = "W"
         x.save()



        messages.success(request, "ทำรายการสำเร็จ !")
        return redirect("/course/event/teachers/form/create/" + str(ev_id))
    # print(instance.ev_date_start.month)
    # regis_i = event_register.objects.get(register_id=register_id)
    
    teacher_data = teacher_income_setting.objects.filter(ev=ev_id)
  
    ids = [1, 2]



    delta = instance.ev_date_end - instance.ev_date_start
    days_difference = delta.days + 1

        
    count_hour_wi = teacher_income_setting.objects.filter(ev=ev_id,pi__in=ids).aggregate(Sum('tis_quantity'))['tis_quantity__sum'] or 0
    count_hour_pi = teacher_income_setting.objects.filter(ev=ev_id,pi=3).aggregate(Sum('tis_quantity'))['tis_quantity__sum'] or 0
    dis_limit = teacher_income_setting.objects.filter(ev=ev_id,pi=3).aggregate(Sum('tis_sum'))['tis_sum__sum'] or 0
    total = instance.limit_price - dis_limit
    listposition = pay_item.objects.filter(
            cancelled=1, active=1)
    list_teacher = teacher.objects.filter(
        module=m.module, cancelled=1, active=1)
    location = location_thai.objects.get(location_id=instance.location_id)

    
    context = {'title': title, 'main_data': instance,  'data': teacher_data,'dis_limit': total,'address':location,
               'form': teacherIncomeSettingForm(module), 'listMenuPermission': objMenu,'teacher':list_teacher,'unit':unitPayChoices,'listposition':listposition,'hour_wi':count_hour_wi,'hour_pi':count_hour_pi,'count_day':days_difference}
    return render(request, 'finance/course_teacher_event_set_income.html', context)


@login_required(login_url='/login')
def course_teacher_event_set_income_form_delete(request):
    id = request.POST['id']
    ev_id = request.POST['ev_id']
    py_id = request.POST['py_id_delete']
    
    try:
        instance = teacher_income_setting.objects.get(pk=id)
    except teacher_income_setting.DoesNotExist:
        instance = None
        return redirect("/course/event/teachers/form/create/" + str(ev_id))
    instance.delete()

    c_event = course_event.objects.get(pk=ev_id)
   
    if py_id == '5':
       data_tac = teacher_income_setting.objects.filter(ev_id=ev_id,active=0,pi_id=py_id).count()
       
       if data_tac > 0 :
         bb = 1000 / data_tac
         teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=py_id).update(tis_sum=bb,tis_compensation=bb)

    if py_id == '6':
        data_tac = teacher_income_setting.objects.filter(ev_id=ev_id,active=0,pi_id=py_id).count()
        if data_tac > 0 :
            bb = 300 / data_tac
            teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=py_id).update(tis_sum=bb,tis_compensation=bb)



    if teacher_income_setting.objects.filter(ev_id=ev_id).count() == 0:
        c_event = course_event.objects.get(pk=ev_id)
        c_event.status = "N"
        c_event.save()

    messages.success(request, "ทำรายการสำเร็จ !")
    return redirect("/course/event/teachers/form/create/" + str(ev_id))



@csrf_exempt
def course_teacher_event_get_income_form_compo(request):
 if request.method == "POST":
        try:
            # Parse JSON data from the request body
            data = json.loads(request.body)
            
            teacher = data.get("teacher_id")
            py = data.get("py")
            
            data = compensation.objects.filter(
            py_id=py, teacher_id=teacher).values().first()
           
            # x = compensation.objects.all()
          
            # Simulate saving the item (replace with database save later)
            if data:
                return JsonResponse(data, status=201,safe=False)
            else:
                data = []
                return JsonResponse(data, status=200,safe=False)

        except json.JSONDecodeError:
            return JsonResponse({"error": data}, status=400,safe=False)

        return JsonResponse({"error": "Only POST method is allowed"}, status=405)

@csrf_exempt
def checkhours(request):
 if request.method == "POST":
        try:
            # Parse JSON data from the request body
            data = json.loads(request.body)
       
            pi = data.get("pi")
            tis_quantity = data.get("tis_quantity")
            ev_id = data.get("ev_id")
            teacher_id = data.get("teacher_id")
            instance = course_event.objects.filter(pk=ev_id).values().first()
            st =['Y','W']
            content = teacher_income_setting.objects.filter(ev_id=ev_id,status__in=st,pi=pi).aggregate(total=Coalesce(Sum('tis_quantity'), Value(0)))
            tttt = teacher_income_setting.objects.filter(ev_id=ev_id,status__in=st,pi=pi).values('pi').annotate(total=Count('pi')) 
            teacher = teacher_income_setting.objects.filter(ev_id=ev_id,status__in=st,pi=pi,teacher_id=teacher_id).count() or 0
         
            data['status_hour'] = True
            data['status_people'] = True
            data['status_teacher'] = True
            if pi == '1' : 
                hour = instance['ev_hour'] or 0
                people = instance['ev_people'] or 0   
                
            # เช็คว่า มีครูฝึกคนนี้รึยัง
            
                totalp = 0
                total = content['total'] + tis_quantity
                for author in tttt:
                    totalp = author['total']
                if hour < total :
                    data['status_hour'] = False
                if people <= totalp:
                    data['status_people'] = False    
                if teacher > 0:
                    data['status_teacher'] = False

            elif  pi == '2' :
              
                hour = instance['ev_hour_two'] or 0
                people = instance['ev_people_two'] or 0

                totalp = 0
                total = content['total'] + tis_quantity
                for author in tttt:
                    totalp = author['total']
                if hour < total :
                    data['status_hour'] = False
                if people <= totalp:
                    data['status_people'] = False    
                if teacher > 0:
                    data['status_teacher'] = False
            elif  pi == '3' :
             
              

                teacher = teacher_income_setting.objects.filter(ev_id=ev_id,status__in=st,pi=pi,teacher_id=teacher_id).count() or 0
                if teacher > 0:
                    data['status_hour'] = True
                    data['status_people'] = True
                    data['status_teacher'] = False
      
            elif  pi == '4' :
             
                 if teacher > 0:
                    data['status_hour'] = True
                    data['status_people'] = True
                    data['status_teacher'] = False
            elif  pi == '4' or pi == '5'or pi == '6'or pi == '7'or pi == '8':
             
                 if teacher > 0:
                    data['status_hour'] = True
                    data['status_people'] = True
                    data['status_teacher'] = False        
       
         
            if data:
                datas = {'status_hour': data['status_hour'],'status_people': data['status_people'],'status_teacher': data['status_teacher']}
      
              
                return JsonResponse(datas, status=201,safe=False)
            else:
                datas = {'status_hour': data['status_hour'],'status_people': data['status_people'],'status_teacher': data['status_teacher']}
         
                return JsonResponse(datas, status=200,safe=False)

        except json.JSONDecodeError:
            return JsonResponse({"error": instance}, status=400,safe=False)

           

@csrf_exempt
def saveeventadmin(request):
 if request.method == "POST":
        try:
            # Parse JSON data from the request body
            data = json.loads(request.body)
            ev_id = data.get("ev_id")
            pi = data.get("pi")
            teacher_id = data.get("teacher_id")
            tis_compensation = data.get("tis_compensation")
            tis_quantity = data.get("tis_quantity")
            tis_sum = data.get("tis_sum")
            tis_unit = data.get("tis_unit")
            expenses = data.get("tis_expenses")
            tis_expenses_type = data.get("expenses_type")
            
         
   
       
          
            instance = course_event.objects.filter(pk=ev_id).first()
      
            if pi == '1' or pi == '2':
              content = teacher_income_setting(
                tis_compensation=tis_compensation,
                tis_unit=tis_unit,
                tis_quantity=tis_quantity,
                tis_sum=tis_sum,
                tis_start_date=instance.ev_date_start,
                tis_end_date=instance.ev_date_end,
                ev_id=ev_id,
                teacher_id=teacher_id,
                pi_id=pi,
                crt_date=dateTimeNow(),
                upd_date=dateTimeNow(),
                status='W',
                register_id='-',
                tis_expenses=expenses,
                expenses_type=tis_expenses_type
                )
              content.save()
              x = course_event.objects.get(ev_id=ev_id)
        
              x.status = 'W'
              x.save()
            datas = {'status':200} 
            if pi == '3':

              content = teacher_income_setting(
                tis_compensation=tis_compensation,
                tis_unit=tis_unit,
                tis_quantity=tis_quantity,
                tis_sum=tis_sum,
                tis_start_date=instance.ev_date_start,
                tis_end_date=instance.ev_date_end,
                ev_id=ev_id,
                teacher_id=teacher_id,
                pi_id=pi,
                crt_date=dateTimeNow(),
                upd_date=dateTimeNow(),
                status='W',
                register_id='-',
                tis_expenses=expenses,
                expenses_type=tis_expenses_type
            )
              content.save()
  
              x = course_event.objects.get(ev_id=ev_id)
        
              x.status = 'W'
              x.save()
             
   
            if pi == '4':

              content = teacher_income_setting(
                tis_compensation=tis_compensation,
                tis_unit=tis_unit,
                tis_quantity=tis_quantity,
                tis_sum=tis_sum,
                tis_start_date=instance.ev_date_start,
                tis_end_date=instance.ev_date_end,
                ev_id=ev_id,
                teacher_id=teacher_id,
                pi_id=pi,
                crt_date=dateTimeNow(),
                upd_date=dateTimeNow(),
                status='W',
                register_id='-',
                tis_expenses=expenses,
                expenses_type=tis_expenses_type
            )
              content.save()
  
              x = course_event.objects.get(ev_id=ev_id)
        
              x.status = 'W'
              x.save()
            datas = {'status':200}
            if pi == '5':    
              content = teacher_income_setting(
                tis_compensation=tis_compensation,
                tis_unit=tis_unit,
                tis_quantity=tis_quantity,
                tis_sum=tis_sum,
                tis_start_date=instance.ev_date_start,
                tis_end_date=instance.ev_date_end,
                ev_id=ev_id,
                teacher_id=teacher_id,
                pi_id=pi,
                crt_date=dateTimeNow(),
                upd_date=dateTimeNow(),
                status='W',
                register_id='-',
                tis_expenses=expenses,
                expenses_type=tis_expenses_type
            )
              content.save()
              x = course_event.objects.get(ev_id=ev_id)
              x.status = 'W'
              x.save()
              tot = 0
              totalpeol = teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=pi).count()
              if totalpeol > 0 :
                  bb = 1000 / totalpeol
                  teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=pi).update(tis_sum=bb,tis_compensation=bb)
            
            datas = {'status':200}


            if pi == '6':    
              content = teacher_income_setting(
                tis_compensation=300,
                tis_unit=tis_unit,
                tis_quantity=tis_quantity,
                tis_sum=300,
                tis_start_date=instance.ev_date_start,
                tis_end_date=instance.ev_date_end,
                ev_id=ev_id,
                teacher_id=teacher_id,
                pi_id=pi,
                crt_date=dateTimeNow(),
                upd_date=dateTimeNow(),
                status='W',
                register_id='-',
                tis_expenses=expenses,
                expenses_type=tis_expenses_type
            )
              content.save()
              x = course_event.objects.get(ev_id=ev_id)
              x.status = 'W'
              x.save()
              tot = 0
            #   totalpeol = teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=pi).count()
            #   if totalpeol > 0 :
            #       bb = 300 / totalpeol
            #       teacher_income_setting.objects.filter(ev_id=ev_id, active=0,pi_id=pi).update(tis_sum=0,tis_compensation=0)
            

            if pi == '7':    
              content = teacher_income_setting(
                tis_compensation=tis_compensation,
                tis_unit=tis_unit,
                tis_quantity=tis_quantity,
                tis_sum=tis_compensation,
                tis_start_date=instance.ev_date_start,
                tis_end_date=instance.ev_date_end,
                ev_id=ev_id,
                teacher_id=teacher_id,
                pi_id=pi,
                crt_date=dateTimeNow(),
                upd_date=dateTimeNow(),
                status='W',
                register_id='-',
                tis_expenses=expenses,
                expenses_type=tis_expenses_type
            )
              content.save()
              x = course_event.objects.get(ev_id=ev_id)
              x.status = 'W'
              x.save()

            if pi == '8':    
              content = teacher_income_setting(
                tis_compensation=tis_compensation,
                tis_unit=tis_unit,
                tis_quantity=tis_quantity,
                tis_sum=tis_compensation,
                tis_start_date=instance.ev_date_start,
                tis_end_date=instance.ev_date_end,
                ev_id=ev_id,
                teacher_id=teacher_id,
                pi_id=pi,
                crt_date=dateTimeNow(),
                upd_date=dateTimeNow(),
                status='Y',
                register_id='-',
                tis_expenses=expenses,
                expenses_type=tis_expenses_type
            )
              content.save()
              pi_x = ['1','2','3','4','5','7']
              chec = teacher_income_setting.objects.filter(ev_id=ev_id,pi_id__in=pi_x)
              status = 'I'
              for check in chec:
                  if check.status == 'W':
                     status = 'W'
                     break
              
              x = course_event.objects.get(ev_id=ev_id)
              x.status = status
              x.save()  

            y = course_event.objects.get(ev_id=ev_id)
          
            uuid_without_dashes = str(teacher_id).replace('-', '')
            teact_user = fact_teacher_user.objects.get(teacher_id=uuid_without_dashes)
            getuserde = user_detail.objects.get(user_id=teact_user.user_id)
            
            msg = 'แจ้งเตือนกดรับงาน'
            
          
            noti = notifications(
                 notification_type='app',
                 title='แจ้งเตือน',
                 message=msg,
                 reference_id='123',
                 reference_type='task',
                 is_read='false',
                 read_at=dateTimeNow(),
                 action_url='/calendarteachers',
                 priority='easy',
                 user_id=teact_user.user_id,
                 created_by='1',cm_id=getuserde.cm_id,
                 crt_date=dateTimeNow(),
                 upd_date=dateTimeNow())
            noti.save()
            


            datas = {'status':200}
            return JsonResponse(datas, status=200,safe=False)

        except json.JSONDecodeError:
            datas = {'status':400}
            return JsonResponse(datas, status=400,safe=False)

        return JsonResponse({"error": "Only POST method is allowed"}, status=405)  



@csrf_exempt
def evenetdel(request):
 if request.method == "POST":
        try:
            # Parse JSON data from the request body
            data = json.loads(request.body)
            ev_id = data.get("id")
           


            instance = teacher_income_setting.objects.get(pk=ev_id)

            register = instance.register_id
            pi_id = instance.pi_id
            evs_id = instance.ev_id
            insevent = course_event.objects.get(pk=instance.ev_id)
            instancexx = teacher_income_setting.objects.filter(ev_id=instance.ev_id,pi_id=pi_id).count()

            
            if instancexx >= 1 :
                if pi_id == 1 or pi_id == 2 or pi_id == 3 or pi_id == 4:
                  instancex = teacher_income_setting.objects.get(pk=ev_id)
                  instancex.delete()
                if pi_id == 7 or pi_id == 8:        
                  instancex = teacher_income_setting.objects.get(pk=ev_id)
                  instancex.delete()  
                # if pi_id == 3:
                #   instancex = teacher_income_setting.objects.get(pk=ev_id)
                #   instancex.delete()
                #   insevent = course_event.objects.get(pk=instance.ev_id)
                #   delta = insevent.ev_date_end - insevent.ev_date_start
                #   days_difference = delta.days + 1
                #   tot = 0
                #   totalpeol = teacher_income_setting.objects.filter(ev_id=evs_id, active=0,pi_id=pi_id,register_id=register).count()
                #   if totalpeol > 0 :
                #    tt_event = insevent.limit_price / totalpeol  # ค่าตอบแทนรายบุคคล
                #    bb = (insevent.limit_price * days_difference) / totalpeol
                #    teacher_income_setting.objects.filter(ev_id=evs_id, active=0,pi_id=pi_id,register_id=register).update(tis_sum=bb,tis_compensation=tt_event)
                #   datas = {'status':200}
                # if pi_id == 4:        
                #   instancex = teacher_income_setting.objects.get(pk=ev_id)
                #   instancex.delete()
                #   insevent = course_event.objects.get(pk=instance.ev_id)
                #   delta = insevent.ev_date_end - insevent.ev_date_start
                #   days_difference = delta.days + 1
                #   tot = 0
                #   totalpeol = teacher_income_setting.objects.filter(ev_id=evs_id, active=0,pi_id=pi_id,register_id=register).count()
                #   if totalpeol > 0 :
                #    tt_event = insevent.limit_price_workhelp / totalpeol  # ค่าตอบแทนรายบุคคล
                #    bb = insevent.limit_price_workhelp / totalpeol
                #    teacher_income_setting.objects.filter(ev_id=evs_id, active=0,pi_id=pi_id,register_id=register).update(tis_sum=bb,tis_compensation=tt_event)
                #   datas = {'status':200}

                if pi_id == 6:        
                  instancex = teacher_income_setting.objects.get(pk=ev_id)
                  instancex.delete()

                  totalpeol = teacher_income_setting.objects.filter(ev_id=evs_id, active=0,pi_id=pi_id,register_id=register).count()
                  if totalpeol > 0:
                   bb = 300 / totalpeol
                   teacher_income_setting.objects.filter(ev_id=evs_id, active=0,pi_id=pi_id,register_id=register).update(tis_sum=bb,tis_compensation=bb)
                  datas = {'status':200}  


                if pi_id == 5:        
                  instancex = teacher_income_setting.objects.get(pk=ev_id)
                  instancex.delete()

                  totalpeol = teacher_income_setting.objects.filter(ev_id=evs_id, active=0,pi_id=pi_id,register_id=register).count()
                  if totalpeol > 0:
                   xx = 1000 / totalpeol
                   teacher_income_setting.objects.filter(ev_id=evs_id, active=0,pi_id=pi_id,register_id=register).update(tis_sum=xx,tis_compensation=xx)
                  datas = {'status':200}    
                # ลบก่อน

                pi_x = ['1','2','3','4','5','7','8']
                chec = teacher_income_setting.objects.filter(ev_id=instance.ev_id,pi_id__in=pi_x)
                status = 'I'
                for check in chec:
                  if check.status == 'W':
                     status = 'W'
                     break
                  if check.status == 'N':
                     status = 'N'
                     break
                
                xx = course_event.objects.get(pk=instance.ev_id)
                xx.status = status
                xx.save()  

                aaa = teacher_income_setting.objects.filter(ev_id=evs_id).count() 
                
                if aaa == 0:
                    x = course_event.objects.get(pk=instance.ev_id)
                    x.status = 'Y'
                    x.save()  

            #                 pi_x = ['1','2','3','4','5','7']
            #   chec = teacher_income_setting.objects.filter(ev_id=ev_id,pi_id__in=pi_x)
            #   status = 'I'
            #   for check in chec:
            #       if check.status == 'W':
            #          status = 'W'
            #          break
              
            #   x = course_event.objects.get(ev_id=ev_id)
            #   x.status = status
            #   x.save()  
            

                datas = {'status':200}
                return JsonResponse(datas, status=200,safe=False)

            else:   
                # instancex = teacher_income_setting.objects.get(pk=ev_id)
                # instancex.delete()
       
                datas = {'status':200,'s':instancexx}
                return JsonResponse(datas, status=200,safe=False)
            
         
           
          
            datas = {'status':200}

            return JsonResponse(datas, status=200,safe=False)
           

        except json.JSONDecodeError:
            datas = {'status':400}
            return JsonResponse(datas, status=400,safe=False)

        return JsonResponse({"error": "Only POST method is allowed"}, status=405) 

@csrf_exempt
def updateteachincom(request):

    data = json.loads(request.body)
    teach_id = data.get("ev_id")

    doc = data.get("doc")
    doc_document = data.get("doc_document")
    doc_in_hrc = data.get("doc_in_hrc")
   
    taxs = tax_setting.objects.get(tax_id=1)

    teacher_income = teacher_income_setting.objects.get(id=teach_id)

   

    if teacher_income.pi_id == 7:
         teacher_income = teacher_income_setting.objects.get(id=teach_id)
         teacher_income.status = 'T'
         teacher_income.tax = taxs.tax
         teacher_income.save()
        

    else:
     teacher_income = teacher_income_setting.objects.get(id=teach_id)
     teacher_income.status = 'T'
     teacher_income.tax = taxs.tax
     teacher_income.save()
    
    content = document(
            doc_number=doc_document,
            title='ขอตั้งเบิกค่าจ้างเหมา ',
            teacher_income_id=teach_id,
            price=teacher_income.tis_sum,
            doc_in_hrc=doc_in_hrc,
            created_at=dateTimeNow(),
         )
    content.save()

    datas = {'status':200}

    return JsonResponse(datas, status=200,safe=False)


@csrf_exempt
def sendwithdraw(request):
    day_current = date.today().day
    data = json.loads(request.body)
    user_id = data.get("user_id")
    year_current = request.GET.get('qyear', date.today().year)
    taxs = tax_setting.objects.get(tax_id=1)

    bill = billing_cycle_setting.objects.filter()
    user = fact_teacher_user.objects.get(user_id=user_id)
    check_income = teacher_income_setting.objects.filter(teacher=user.teacher_id,status="I",active=0)

    select_bill = 0
    

    for check in check_income:
        end_date = check.tis_end_date
        tis_group = ''
        end_day = end_date.day
        end_month = end_date.month
        
        get_last_day = last_day_of_month(
            datetime.date(int(year_current), end_month, 1))
        last_day = get_last_day.day
       
        for bills in bill:
            start = bills.bcs_start_day
            end = bills.bcs_end_day
                # เช็คว่าอยู่ในรอบต้นเดือน รึ ปลายเดือน
            if start <= end_day <= end: 
                select_bill = bills.id
                break
        if select_bill == 1:
            billone = billing_cycle_setting.objects.get(id=1)
            start = billone.bcs_start_day
            end = billone.bcs_end_day
            tis_group = f"{start} - {end}"
        else :  
            billone = billing_cycle_setting.objects.get(id=2)
            start = billone.bcs_start_day
            end = last_day
            tis_group = f"{start} - {end}"
      

        teacher_income = teacher_income_setting.objects.get(id=check.id)
        teacher_income.tis_group = tis_group
        teacher_income.status = 'S'
        teacher_income.tax = taxs.tax
        teacher_income.save()
            # ถ้าเดือนสุดท้ายน้อยกว่าค่า day_end ที่ตั้งไว้ ให้เอาเดือนสุดท้ายมาตั้งใหม่
            # if last_day <= day_end:
                
            #     day_end = last_day
        
            # instance = teacher_income_setting.objects.filter(
            #     active=0,
            #     tis_start_date__day__gte=day_start,
            #     tis_end_date__day__lte=day_end,
            #     tis_end_date__month=month,
            #     tis_end_date__year=year_current,
            #     status="I"
            # )
    
    
            # day_current  วันปัจจุบัน มากกว่า รึเท่ากับ 
            # if day_current >= day_end and instance.count() >= 1:
            #     instance.update(active=1, tis_group=tis_group,status='S',
            #                     upd_date=dateTimeNow())
        # obj2 = []
     

   
 

    # user = fact_teacher_user.objects.get(user_id=user_id)
    # teacher_income = teacher_income_setting.objects.filter(teacher=user.teacher_id,status="I",active=0)
    # teacher_income = teacher_income_setting.objects.filter(
    #             active=0,
    #             tis_start_date__day__gte=day_start,
    #             tis_end_date__day__lte=day_end,
    #             tis_end_date__month=month,
    #             tis_end_date__year=year_current,
    #             status="I"
    #         )
    # for r3 in teacher_income:
    #  teacher_income = teacher_income_setting.objects.get(id=r3.id)
    #  teacher_income.status = 'S'
    #  teacher_income.active = 1
    #  teacher_income.tax = taxs.tax
    #  teacher_income.save()

    datas = {'status':200}
    return JsonResponse(datas, status=200,safe=False)


def withdraw_list(request):
    user_id = request.user.id
    # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
        
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values(
        "group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    try:
        m = user_group.objects.get(user=user_id)
    except user_group.DoesNotExist:
        m = None
        return render(request, '404.html')

    
   
    try:
        getteachid = fact_teacher_user.objects.get(user_id=user_id)
        obj = []
        pi = ['1','2','3','4','5','6','7']
        teacher_income = teacher_income_setting.objects.filter(teacher_id=getteachid.teacher_id,status='I',pi_id__in=pi)
        for rs in teacher_income:
            
            event = course_event.objects.get(ev_id=rs.ev_id)
            cours = course.objects.get(course_id=event.course_id)
            pay = pay_item.objects.get(id=rs.pi_id)

            r = {'pay_name':pay.pi_name,'ev_date_start':event.ev_date_start,'ev_date_end':event.ev_date_end,'ev_generation':event.ev_generation,'pi':rs.pi_id,'course_code':cours.course_code,'course_name':cours.course_name,'tis_sum':rs.tis_sum,'tis_unit':rs.tis_unit,'tis_quantity':rs.tis_quantity,'tis_compensation':rs.tis_compensation}
        
            obj.append(r)
        
        context = {'title': defaultTitle, 'listMenuPermission': objMenu,'data':obj}
    except fact_teacher_user.DoesNotExist:
        getteachid = None
        return redirect("/")
    
    

    return render(request, 'finance/order_withdraw.html',context)



def withdraw_list_commission(request):

   
    user_id = request.user.id
     # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
    path = request.path
    cleaned_path = path.strip('/')    
    checkpa = checkpermi(cleaned_path,cm_id)
    # คนเปิดบิลที่ติดล็อคค่าคอม เข้าหน้านี้ได้เพื่อกำหนดค่าคอม
    if checkpa == 0 and not creator_missing_com_bills(user_id):
        return render(request, '403.html')    
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values("group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    title = defaultTitle
    listposition = pay_item.objects.filter(
            cancelled=1, active=1)
    list_teacher = teacher.objects.filter(cancelled=1, active=1)
    commit = com_head.objects.filter(is_active=1)
    
    context = {'title': title,'listMenuPermission': objMenu,'teacher':list_teacher,'listposition':listposition,'commit':commit}
    return render(request, 'course/calendar_event_all_com.html', context)




@login_required(login_url='/login')
def com_lock(request):
    """หน้าล็อค: คนเปิดบิลเงินสดเดือนนี้ที่ยังกำหนดค่าคอมไม่ครบ (ดู ComLockMiddleware)"""
    from ..functions import user_sale_perms
    bills = creator_missing_com_bills(request.user.id) if user_sale_perms(request) else []
    if not bills:
        request.session.pop('com_lock_ok_until', None)
        return redirect('/')
    return render(request, 'finance/com_lock.html', {'title': defaultTitle, 'bills': bills})


def withdraw_list_one_com(request):

   
    user_id = request.user.id
   
     # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values("group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    title = defaultTitle

    # แสดงเฉพาะค่าคอมจากบิลเงินสด (เครดิตไม่แสดง)
    commit = _cash_commissions_pending(user_id)
    total_all = 0
    obj = []
    s = '0'
    for r in commit:
        content_main = register_main.objects.select_related("course","ev").filter(register_id=r.register_id).first()
        paymet = register_payment_items.objects.select_related('rp').filter(register_id=r.register_id,rp_id=r.rpi_id).first()
        stage = commissionstages.objects.filter(stage_id=r.stage_id).first()
        if content_main is None or paymet is None or stage is None:
            continue  # ข้อมูลบิลไม่ครบ ข้ามรายการนี้แทนการ error ทั้งหน้า


        #### คำนวน ####

        base = com_base_amount(paymet)  # บิลมัดจำใช้ยอดจ่ายจริง
        getpricebill_before_vat = base
        getpricebill_after_vat = (base * 7) / 107

       
        after_vat_cal = getpricebill_before_vat - getpricebill_after_vat 
        
      
     
        getcom = ((stage.commission_rate) / 100 )
    
        total = Decimal(after_vat_cal) * Decimal(getcom)

        total_all += total

        


    
       
        r = {'rpi_price_result':paymet.rpi_price_result,'register_number':content_main.register_number,'rp_doc_number':paymet.rp.rp_doc_number,"course_name":content_main.course.course_name,'ev_generation':content_main.ev.ev_generation,'stage_name':stage.stage_name,'commission_rate':stage.commission_rate,"couse_name":content_main.course.course_name,"ev_date_start":content_main.ev.ev_date_start,"ev_date_end":content_main.ev.ev_date_end,'price_com':total,'getpricebill_after_vat':getpricebill_after_vat,'after_vat_cal':after_vat_cal}
        obj.append(r)

        d = Decimal(total_all)
        s = '{0:.2f}'.format(d)

        
    context = {'title': title,'listMenuPermission': objMenu,'data':obj,'user_id':user_id,'total_all':s}
    return render(request, 'finance/commit_withdraw.html',context)



def withdraw_list_one(request):
    user_id = request.user.id
    # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
        
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values(
        "group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    try:
        m = user_group.objects.get(user=user_id)
    except user_group.DoesNotExist:
        m = None
        return render(request, '404.html')

    
   
    try:
        getteachid = fact_teacher_user.objects.get(user_id=user_id)
        obj = []
        pi = ['1','2','3','4','5','7']
        totalp = 0
        teacher_income = teacher_income_setting.objects.filter(teacher_id=getteachid.teacher_id,status='I',pi_id__in=pi,active=0)
        
        name_con = '-'
        for rs in teacher_income:
            requirements = 'ไม่มี'
            regbyev = register_main.objects.filter(ev_id=rs.ev)
            
            total_rq_quta = 0
            for aaa in regbyev:
                
                try:
                    bbbb = register_payment.objects.filter(register_id=aaa.register_id,status_bill='Y').first()
                    if bbbb:
                        total_rq_quta += bbbb.rp_quota
                except register_payment.DoesNotExist:  
                        bbbb = 0
            
            event = course_event.objects.get(ev_id=rs.ev_id)
            
            select = 0
            price = 0
            tis_compensation = 0
           
            

            if int(event.condition_type) == 1:
                
                requirements = 'มี'
            if int(rs.pi_id) == 1:
           
             if event.condition_type == '1':  # เช็คว่า วิทยากร มีเงื่อนไขไหม
                
                checkcourse = condition.objects.filter(conhead=event.condition_id).first() 
                
                checkhead = conhead.objects.filter(conhead_id=checkcourse.conhead_id).first() 
                checkcourse_con = course.objects.get(course_id=checkhead.course_id)
          
                if checkcourse_con.is_type_condition == '1':
                   icont = condition.objects.filter(conhead=event.condition_id).order_by('student')
                   for iconts in icont:
                      typet = iconts.type
                      if iconts.type_add == '1': 
                       if typet == '1':
                        if total_rq_quta > iconts.student:
                            select = iconts.condition_id
                            break
                       elif typet == '2':
                    
                        if iconts.student < total_rq_quta:
                            select = iconts.condition_id
                            break
                       elif typet == '3':
                        if iconts.student == total_rq_quta: 
                            select = iconts.condition_id
                            break   

                else : 
                   icont = condition.objects.filter(conhead=event.condition_id).order_by('action')
                   for iconts in icont:
                     if iconts.action == '0': 
                        print('เช็คลบก่อนน',iconts.action)
                        checkcon = condition.objects.filter(conhead=event.condition_id,action='2').order_by('student')
                     elif iconts.action == '1':  
                        print('เช็คบวกที่หลัง',iconts.action) 
                        checkcon = condition.objects.filter(conhead=event.condition_id,action='1').order_by('-student')
                     for checkcons in checkcon:
                        if total_rq_quta > checkcons.student:
                            select = checkcons.condition_id
                            
                            break
                        else:
                           select = 0
                          
 
             if select != 0:
              
              totalselect = condition.objects.get(condition_id=select)
              head =  conhead.objects.get(conhead_id=totalselect.conhead.conhead_id)
              checkcourse_con = course.objects.get(course_id=checkhead.course_id)
              if checkcourse_con.is_type_condition == '1':
                 
                 price = int(rs.tis_quantity) * (totalselect.price)
                 name_con = head.name
                 tis_compensation = totalselect.price
              else:   
                 
                 if totalselect.action == '1':
                    tis_quantity = int(rs.tis_quantity) + int(totalselect.hour)
                    price = int(rs.tis_compensation) * (tis_quantity)
                    tis_compensation = rs.tis_compensation
                    name_con = head.name
                    
                 else :
                    price = int(rs.tis_quantity) * (totalselect.price)
                    name_con = head.name
                    tis_compensation = totalselect.price
                    
             else:
                
                price = int(rs.tis_quantity) * (rs.tis_compensation)  
                name_con = '-'
                tis_compensation = rs.tis_compensation
               
        
            else :    
            
             if int(rs.pi_id) == 2:
              price = int(rs.tis_quantity) * (rs.tis_compensation)  
              tis_compensation = rs.tis_compensation        
              
             elif int(rs.pi_id) == 3:
            
              price = int(rs.tis_quantity) * (rs.tis_compensation) 
              tis_compensation = rs.tis_compensation

             elif int(rs.pi_id) == 4:
            
              price = int(rs.tis_quantity) * (rs.tis_compensation) 
              tis_compensation = rs.tis_compensation
             elif int(rs.pi_id) == 5:
              
              tot = teacher_income_setting.objects.filter(ev_id=rs.ev,pi=5).count()
              all = 1000 
              price = all / tot
              tis_compensation = all / tot

             elif int(rs.pi_id) == 7: 
              price = int(rs.tis_quantity) * (rs.tis_compensation) 
              tis_compensation = rs.tis_compensation


          
            cours = course.objects.get(course_id=event.course_id)
            pay = pay_item.objects.get(id=rs.pi_id)
         
            
            start = str(event.ev_date_start)
          
            end = str(event.ev_date_end)
            y, m, d = end.split("-")
            Y, mM, dD = start.split("-")
            day_of_week = event.ev_date_start.weekday()
           
           
            if day_of_week:
             
             try:
                
                if day_of_week == 0:
                    dt = "จ"
                elif day_of_week == 1: 
                    dt = "อ"  
                elif day_of_week == 2:
                    dt = "พ"  
                elif day_of_week == 3: 
                    dt = "พฤ" 
                elif day_of_week == 4: 
                    dt = "ศ"
                elif day_of_week == 5:
                    dt = "ส"
                elif day_of_week == 6:   
                    dt = "อา"           
             except ValueError:
                dt = "-"
            else:
             dt = "จ"
            
            totalp += price
            
            r = {'daynum':dD,'day':dt,'pay_name':pay.pi_name,'ev_date_start':event.ev_date_start,'ev_date_end':event.ev_date_end,'ev_generation':event.ev_generation,'pi':pay.pi_name,'course_code':cours.course_code,'course_name':cours.course_name,'tis_sum':rs.tis_sum,'tis_unit':rs.tis_unit,'tis_quantity':rs.tis_quantity,'tis_compensation':rs.tis_compensation,'total_rq_quta':total_rq_quta,'price':price,'requirements':requirements,'name_con':name_con,'tis_compensation':tis_compensation}
        
            obj.append(r)
        
        context = {'title': defaultTitle, 'listMenuPermission': objMenu,'data':obj,'total_all':totalp,'user_id':user_id}
    except fact_teacher_user.DoesNotExist:
        getteachid = None
        return redirect("/")
    
    

    return render(request, 'finance/teachers_withdraw.html',context)




def com_base_amount(item):
    """ยอดที่ใช้คิดค่าคอมของรายการบิล (รวม VAT)
    - บิลมัดจำ (Deposit): rpi_price_result เป็นราคาเต็มของคอร์ส -> ใช้ยอดที่จ่ายจริง rpi_pay
      ส่วนที่เหลือไปคิดค่าคอมตอนชำระบิลค้างชำระ (Deposit2) รวมกันแล้วเท่าราคาคอร์ส
    - ประเภทอื่น: rpi_price_result"""
    if item.type_payment == 'Deposit':
        return item.rpi_pay
    return item.rpi_price_result


# ค่าคอมบิลมัดจำที่ตั้งเบิกจากราคาเต็มก่อนวันนี้ ถือว่าจ่ายไปแล้ว ไม่แก้ (บิลที่ 2 ไม่มีค่าคอม กันจ่ายซ้ำ)
# ตั้งแต่วันนี้ แยกค่าคอมตามบิลเสมอ (ผู้ใช้กำหนด: เริ่มรอบ พ.ย. 69 รอบ 1-20)
SPLIT_COM_FROM = datetime.date(2026, 11, 1)


def recalc_com_income(w, base):
    """คำนวณรายการเบิกค่าคอม (com_income_setting) ใหม่จากยอด base (รวม VAT) สูตรเดียวกับ create_com_income"""
    fact = fact_commission.objects.filter(commit_id=w.com_id).first()
    stage = commissionstages.objects.filter(stage_id=fact.stage_id).first() if fact else None
    if stage is None:
        return False
    after_vat_cal = base - (base * 7) / 107
    total = Decimal(after_vat_cal) * Decimal(stage.commission_rate / 100)
    taxaum = total * Decimal(w.tax or 0) / 100
    w.tis_com_before_vat = base
    w.tis_com_after_vat = after_vat_cal
    w.tis_com_before_tax = total
    w.tis_com_after_tax = total - taxaum
    w.upd_date = dateTimeNow()
    w.save(update_fields=['tis_com_before_vat', 'tis_com_after_vat', 'tis_com_before_tax',
                          'tis_com_after_tax', 'upd_date'])
    return True


DEPOSIT_FULL_PAID = -1  # ค่าคืนของ copy_deposit_commission: บิลมัดจำได้ค่าคอมเต็มจำนวนไปแล้ว บิลที่ 2 ห้ามมีค่าคอม


def copy_deposit_commission(register_id, new_rp_id, copy=True):
    """บิลค้างชำระ (Deposit2) เทียบกับบิลมัดจำ (Deposit)
    - ค่าคอมบิลมัดจำตั้งเบิกจากราคาเต็มตั้งแต่ SPLIT_COM_FROM -> คำนวณใหม่จากยอดจ่ายจริง (แยกตามบิล)
    - ค่าคอมบิลมัดจำตั้งเบิกจากราคาเต็มก่อน SPLIT_COM_FROM (จ่ายไปแล้ว) -> ตั้งประเภทค่าคอมให้บิลนี้ ไม่สร้างค่าคอม
      คืน DEPOSIT_FULL_PAID
    - copy=True: สร้างประเภทค่าคอม + ค่าคอมแต่ละ stage (ผู้รับเดิม) ตามบิลมัดจำ
      copy=False: ไม่สร้าง ให้คนออกบิลกำหนดค่าคอมเองที่ finance/sale/commission
    ข้าม (คืน 0) ถ้าไม่ใช่บิลเงินสด / หลักสูตรไม่มีค่าคอม / บิลยอด 0 / บิลนี้มีค่าคอมแล้ว / บิลมัดจำยังไม่มีค่าคอม
    คืนจำนวนรายการค่าคอมที่สร้าง"""
    reg_hex = uuid.UUID(str(register_id)).hex
    reg = register_main.objects.select_related('course').filter(register_id=reg_hex).first()
    if reg is None or reg.pay_type != 1 or (reg.course_id and reg.course.has_commission == 0):
        return 0
    if fact_commission.objects.filter(register_id=reg_hex, rpi_id=new_rp_id).exists():
        return 0
    new_item = register_payment_items.objects.filter(rp_id=new_rp_id).first()
    if new_item is None or (new_item.rpi_price_result or 0) <= 0:
        return 0  # บิลยอด 0 ไม่มีค่าคอม

    dep_item = register_payment_items.objects.select_related('rp').filter(
        register_id=reg_hex, type_payment='Deposit').order_by('-rp_id').first()
    if dep_item is None or dep_item.rp.commit_head == 0:
        return 0
    dep_rows = list(fact_commission.objects.filter(register_id=reg_hex, rpi_id=dep_item.rp_id).order_by('stage_id'))
    if not dep_rows:
        return 0

    full_rows = list(com_income_setting.objects.filter(
        com_id__in=[r.commit_id for r in dep_rows],
        tis_com_before_vat__gt=float(dep_item.rpi_pay) + 0.01,
    ).exclude(status='C'))
    # รายการเบิกบิลมัดจำที่ตั้งเบิกจากราคาเต็ม ตั้งแต่ SPLIT_COM_FROM (ยังไม่จ่าย) -> คำนวณใหม่จากยอดจ่ายจริง แล้วแยกค่าคอมตามบิล
    if full_rows and all(w.crt_date.date() >= SPLIT_COM_FROM for w in full_rows):
        for w in full_rows:
            recalc_com_income(w, dep_item.rpi_pay)
        full_rows = []
    if full_rows:
        # ได้ค่าคอมครบแล้วจากบิลมัดจำ: ตั้งประเภทค่าคอมไว้ (ไม่ติดล็อค / ไม่ให้เลือกประเภทซ้ำในหน้า commission)
        # แต่ไม่สร้างรายการค่าคอม กันจ่ายซ้ำ
        register_payment.objects.filter(rp_id=new_rp_id).update(commit_head=dep_item.rp.commit_head)
        return DEPOSIT_FULL_PAID
    if not copy:
        return 0

    register_payment.objects.filter(rp_id=new_rp_id).update(commit_head=dep_item.rp.commit_head)
    fact_commission.objects.bulk_create([
        fact_commission(register_id=reg_hex, stage_id=r.stage_id, user_id=r.user_id,
                        rpi_id=new_rp_id, status='N', com_head_id=r.com_head_id)
        for r in dep_rows
    ])
    return len(dep_rows)


def _cash_commissions_pending(user_id):
    """ค่าคอมที่ยังไม่เบิก (status N) ของ user ที่มาจากบิลเงินสด (register_main.pay_type = 1)"""
    import uuid
    if not user_id:
        return []
    rows = list(fact_commission.objects.filter(status='N', user_id=user_id).order_by("stage_id"))
    reg_ids = set()
    for r in rows:
        try:
            reg_ids.add(uuid.UUID(str(r.register_id)).hex)
        except (ValueError, TypeError):
            pass
    # ไม่นับหลักสูตรที่ตั้งว่าไม่มีค่าคอม (course.has_commission = 0) -> ไม่สร้างรายการเบิก
    cash_ids = {u.hex for u in register_main.objects.filter(
        register_id__in=reg_ids, pay_type=1).exclude(
        course__has_commission=0).values_list('register_id', flat=True)}
    return [r for r in rows if str(r.register_id).replace('-', '') in cash_ids]


def create_com_income(rows):
    """สร้างรายการเบิกค่าคอม (com_income_setting status S) จาก fact_commission ที่ส่งเข้ามา
    แล้วเปลี่ยน fact_commission เป็น Y — ใช้ทั้งปุ่มเบิกค่าตอบแทน และตอนกรอก RV ของบิลเครดิต
    คืนค่า list ของ commit_id ที่เบิกสำเร็จ"""
    day_curr = date.today()
    get_last_day = last_day_of_month(datetime.date(day_curr.year, day_curr.month, 1))
    tis_group = '1 - 20' if 1 <= day_curr.day <= 20 else f"21 - {get_last_day.day}"

    taxs = tax_setting.objects.get(tax_id=1)
    withdraw_ids = []
    for r in rows:
        if not r.user_id:
            continue  # ยังไม่กำหนดพนักงานขาย สร้างรายการเบิกไม่ได้
        if com_income_setting.objects.filter(com_id=r.commit_id).exclude(status='C').exists():
            continue  # เคยสร้างรายการเบิกไปแล้ว กันซ้ำ
        getdaybill = register_main.objects.select_related("course","ev").filter(register_id=r.register_id).first()
        paymet = register_payment_items.objects.filter(register_id=r.register_id,rp_id=r.rpi_id).first()
        stage = commissionstages.objects.filter(stage_id=r.stage_id).first()
        if getdaybill is None or paymet is None or stage is None:
            continue  # ข้อมูลไม่ครบ ไม่เบิก และไม่เปลี่ยนสถานะ

        #### คำนวน ####
        base = com_base_amount(paymet)  # บิลมัดจำใช้ยอดจ่ายจริง
        getpricebill_before_vat = base  #### ก่อน vat ####
        getpricebill_after_vat = (base * 7) / 107   #### ค่า vat 7% ####
        after_vat_cal = getpricebill_before_vat - getpricebill_after_vat  #### ยอดเงินหักvat ####
        getcom = ((stage.commission_rate) / 100 ) #### แปลงrate ####
        total = Decimal(after_vat_cal) * Decimal(getcom) #### ค่าคอมตาม rate ####
        taxaum = (Decimal(after_vat_cal) * Decimal(getcom) *  taxs.tax_com) / 100
        total_result = total - taxaum

        com_income_setting(
            tis_com_before_vat=getpricebill_before_vat,
            tis_com_after_vat=after_vat_cal,
            tis_com_before_tax=total,
            tis_com_after_tax=total_result,
            tis_group=tis_group,
            active=0,
            ev_id=getdaybill.ev.ev_id,
            register_id=r.register_id,
            tax=taxs.tax_com,
            com_id=r.commit_id,
            course=getdaybill.course,
            user_id=r.user_id,
            status='S',
            tis_start_date=day_curr,
            crt_date=dateTimeNow(),
            upd_date=dateTimeNow(),
        ).save()
        withdraw_ids.append(r.commit_id)

    fact_commission.objects.filter(commit_id__in=withdraw_ids).update(status='Y')
    return withdraw_ids


@csrf_exempt
def sendwithdrawcom(request):
    data = json.loads(request.body)
    user_id = data.get("user_id")
    # เบิกเฉพาะค่าคอมจากบิลเงินสด ให้ตรงกับที่แสดงในหน้า finance/sale/com
    create_com_income(_cash_commissions_pending(user_id))
    datas = {'status':user_id}
    return JsonResponse(datas, status=200,safe=False)





def withdraw_list_overduepayment(request):

    user_id = request.user.id
     # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values("group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    title = defaultTitle
    listposition = pay_item.objects.filter(
            cancelled=1, active=1)
    list_teacher = teacher.objects.filter(cancelled=1, active=1)
    getcustomer = customers.objects.filter()
    context = {'title': title,'listMenuPermission': objMenu,'teacher':list_teacher,'listposition':listposition,'customers':getcustomer}
    return render(request, 'course/calendar_overduepayment.html', context)


def withdraw_list_overduepayment_details(request,register_id):
 
    user_id = request.user.id
     # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values("group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    title = defaultTitle
    
    getorder = register_main.objects.select_related("course","ev").get(register_id=register_id)
    getpayment = register_payment_items.objects.select_related("rp").filter(register_id=register_id)
    getpaorver = register_payment_items.objects.filter(register_id=register_id).order_by('rpi_id').first()
    getpabill = register_payment_items.objects.filter(register_id=register_id).count()
    
    product_price = 0
    product_price = getpaorver.rpi_price
    # if getpaorver.type_payment == 'cash_full':
    #     product_price = getpaorver.rpi_price
    # else :    
    #     product_price = getpaorver.rpi_price

    factcus = fact_customer.objects.get(register=register_id)
    list_teacher = teacher.objects.filter(cancelled=1, active=1)
    getcustomer = customers.objects.get(customer_id=factcus.customer.customer_id)
    context = {'title': title,'listMenuPermission': objMenu,'teacher':list_teacher,'customers':getcustomer,'getorder':getorder,'getpayment':getpayment,'register_id':register_id,'product_price':product_price,'getpabill':getpabill}
    return render(request, 'course/calendar_overduepayment_details.html', context)





def withdraw_list_pay(request, register_id):
    user_id = request.user.id
    # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values(
        "group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)

    title = defaultTitle
    try:
        content = fact_customer.objects.select_related(
            "register","customer").get(register_id=register_id)
    except:
        content = None
        return redirect("/")
   
    content_regist = register_main.objects.select_related(
        "seller", "ev").prefetch_related("student_register").get(register_id=register_id)

    # ชำระบิลที่ 2 แล้ว (ค้างชำระมีแค่ 2 บิล) -> ไม่ให้ชำระซ้ำ
    if content_regist.orderstatus == 'Completed':
        messages.warning(request, "ใบสมัครนี้ชำระครบแล้ว")
        return redirect("/finance/overduepayment/" + str(register_id))

    des_bill = desciption_bill.objects.all().order_by('seq')
    regbyev = register_main.objects.filter(ev_id=content_regist.ev_id)
    total_rq_quta = 0

    signature = fact_signature.objects.select_related('user').all()
    
    

    for aaa in regbyev:
        
        try:
            bbbb = register_payment.objects.filter(register_id=aaa.register_id).first()
            if bbbb:
             total_rq_quta += bbbb.rp_quota
             
        except register_payment.DoesNotExist:  
      
            bbbb = 0
    content_course = course_event.objects.select_related(
        "course").get(ev_id=content_regist.ev_id)
    
    list_user = User.objects.filter(is_staff=0, is_active=1).prefetch_related('user_group_ref')
    # ถ้าเป็นบุคคลให้ส่งข้อมูลนักเรียนไปด้วย
    total_ca_quta = content_regist.ev.ev_training - total_rq_quta
    
    if content_regist.customer_type == 1:
        try:
            student_data = student.objects.filter(
                register_id=register_id).first()
        except:
            student_data = None
    else:
        student_data = None
    # print(content)
    course_list = course.objects.filter(is_show_order='Y',cancelled=1)
    uuid_without_dashes = str(register_id).replace('-', '')
    
    addon = add_on.objects.filter(register_id=uuid_without_dashes,status='Y')

    total_price = add_on.objects.filter(register_id=uuid_without_dashes,status='Y').aggregate(Sum('rpi_price_result'))["rpi_price_result__sum"] or 0
    price_orver = register_payment_items.objects.get(register_id=register_id)
    
    orver = ((price_orver.rpi_price * price_orver.rpi_quantity)) - ((price_orver.rpi_price_pay)  + (price_orver.rpi_price_discount))

   
    context = {'title': title,  'data': content.customer, 'listMenuPermission': objMenu,'des_bill':des_bill,'manage':signature,'course_list':course_list,'addon':addon,'total_price_add_on':total_price,'datas':register_id,'orver':orver,
               'content_regist': content_regist, 'content_course': content_course, 'student_data': student_data,'quata':total_ca_quta,'ev_training':content_regist.ev.ev_training,'list_user':list_user}
    return render(request, 'register/register_payment_pay.html', context)



def listbill(request):
   
    user_id = request.user.id
    # Menu
    try:
        u = user_detail.objects.get(user_id=user_id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
        
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values(
        "group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)

        title = defaultTitle
    try:
        m = user_group.objects.get(user=user_id)
    except user_group.DoesNotExist:
        m = None
        return render(request, '404.html')
    
     
    rp_doc_numberd = request.GET.get('rp_doc_number')

    content = register_payment.objects.select_related(
        'register').filter(rp_doc_number=rp_doc_numberd)

    # รายการบิลที่ยกเลิกแล้ว แสดงด้านล่างหน้า
    cancelled = register_payment.objects.select_related('register').filter(
        status_bill='C').order_by('-upd_date', '-crt_date')

    context = {'title': title, 'listMenuPermission': objMenu,'data':content,'cancelled':cancelled}
    return render(request, 'finance/billing_cycle_cancel.html', context)



def cancellistbill(request):
    
    rp_ids = request.POST['rp_id']
    ucon = register_payment.objects.get(rp_id=rp_ids,status_bill='Y')
   
    crtdate = ucon.crt_date.strftime('%Y-%m-%d')

    # ucon.status_bill = 'C'
    # ucon.save()
    # uuid_without_dashes = str(ucon.register.register_id).replace('-', '')

    # com = com_income_setting.objects.filter(register_id=uuid_without_dashes)
    
    # for rs in com:
        
    #     coms = com_income_setting.objects.get(com_id=rs.com_id)
    #     coms.status = 'C'
    #     coms.save()

    naive_dt = datetime.datetime.now()
    formatted_date = naive_dt.strftime('%Y-%m-%d')


    ucon = register_payment.objects.get(rp_id=rp_ids,status_bill='Y')
    ucon.status_bill = 'C'
    ucon.upd_date = timezone.now()  # ใช้เป็นวันที่ยกเลิกในตารางบิลที่ยกเลิก
    ucon.save()
    uuid_without_dashes = str(ucon.register.register_id).replace('-', '')
    com = com_income_setting.objects.filter(register_id=uuid_without_dashes)
    for rs in com:
            coms = com_income_setting.objects.get(com_id=rs.com_id)
            coms.status = 'C'
            coms.save()
    messages.success(request, "ยกเลิกเรียบร้อย!")
    return redirect("/finance/billing/cancelbill")
   

EDITBILL_ROUTE = 'finance/billing/editbill'
# ยกมาจาก branch idc: แก้ไข register_payment / register_payment_items / add_on
EDIT_BILL_FIELDS = ['rp_code_customer', 'rp_name_customer', 'rp_tax', 'rp_branch', 'rp_address',
                    'rp_phone', 'rp_email', 'rp_name_contact', 'rp_ref1', 'rp_ref2']
EDIT_BILL_DATE_FIELDS = ['rp_confirm_date_price', 'rp_date_delivery']
EDIT_ITEM_TEXT_FIELDS = ['rpi_code', 'rpi_name', 'rpi_unit', 'vat', 'stmetc']
EDIT_ITEM_FLOAT_FIELDS = ['rpi_price', 'rpi_price_discount', 'rpi_price_total', 'rpi_price_vat',
                          'rpi_price_result', 'rpi_pay', 'rpi_price_pay']
EDIT_ADDON_TEXT_FIELDS = ['course_code', 'order_list', 'unit']
EDIT_ADDON_FLOAT_FIELDS = ['rpi_price', 'rpi_price_discount', 'rpi_price_result']


def _edit_bill_menu(request):
    try:
        u = user_detail.objects.get(user_id=request.user.id)
        cm_id = u.cm
    except user_detail.DoesNotExist:
        cm_id = 0
    if checkpermi(EDITBILL_ROUTE, cm_id) == 0:
        return None
    listMenuPermission = category_program_permission.objects.filter(cm_id=cm_id).values(
        "group_value", "group_label").annotate(dcount=Count('group_value')).order_by("group_label")
    objMenu = []
    for rs in list(listMenuPermission):
        children = category_program_permission.objects.filter(
            cm_id=cm_id, group_value=rs['group_value']).order_by("page_label")
        r = {'group_label': rs['group_label'],
             'group_value': rs['group_value'], 'children': children}
        objMenu.append(r)
    return objMenu


def _post_number(value, label, is_int=False):
    value = (value or '').strip().replace(',', '')
    if value == '':
        return 0
    try:
        return int(float(value)) if is_int else float(value)
    except ValueError:
        raise ValueError("กรุณากรอกตัวเลขให้ถูกต้อง: " + label)


@login_required(login_url='/login')
def editbill_list(request):
    objMenu = _edit_bill_menu(request)
    if objMenu is None:
        return render(request, '403.html')

    rp_doc_number = (request.GET.get('rp_doc_number') or '').strip()
    content = []
    if rp_doc_number:
        content = register_payment.objects.select_related('register').filter(
            rp_doc_number__icontains=rp_doc_number).order_by('-rp_id')[:50]

    context = {'title': defaultTitle, 'listMenuPermission': objMenu,
               'data': content, 'rp_doc_number': rp_doc_number}
    return render(request, 'finance/billing_edit_list.html', context)


@login_required(login_url='/login')
def editbill_form(request, rp_id):

    objMenu = _edit_bill_menu(request)
    if objMenu is None:
        return render(request, '403.html')

    try:
        ucon = register_payment.objects.select_related('register').exclude(status_bill='C').get(rp_id=rp_id)
    except register_payment.DoesNotExist:
        messages.error(request, "ไม่พบบิล หรือบิลถูกยกเลิกแล้ว")
        return redirect('editbill_list')

    # add_on ผูกกับบิลผ่าน register_id (ใบพิมพ์ใช้ register_id เป็นหลัก)
    # คอลัมน์จริงใน DB: course_code/unit varchar(255), order_list text (ไม่ใช่ 20 ตาม model)
    uid_nd = str(ucon.register_id).replace('-', '')
    items = register_payment_items.objects.filter(rp_id=ucon.rp_id).order_by('rpi_id')
    addons = add_on.objects.filter(register_id=uid_nd, status='Y').order_by('addon_id')

    if request.method == 'POST':
        P = request.POST
        try:
            with transaction.atomic():
                # ── register_payment ──
                for field in EDIT_BILL_FIELDS:
                    if field in P:
                        setattr(ucon, field, P[field].strip())
                for field in EDIT_BILL_DATE_FIELDS:
                    if field in P:
                        setattr(ucon, field, P[field] or None)
                ucon.upd_date = dateTimeNow()
                ucon.save()

                # ── register_payment_items ──
                for item in items:
                    s = '_' + str(item.rpi_id)
                    for field in EDIT_ITEM_TEXT_FIELDS:
                        if field + s in P:
                            setattr(item, field, P[field + s].strip())
                    item.rpi_quantity = _post_number(P.get('rpi_quantity' + s), 'จำนวน', True)
                    for field in EDIT_ITEM_FLOAT_FIELDS:
                        setattr(item, field, _post_number(P.get(field + s), field))
                    if 'stmdate' + s in P:
                        item.stmdate = P['stmdate' + s] or None
                    item.save()

                # ── add_on เดิม ──
                for ao in addons:
                    s = '_' + str(ao.addon_id)
                    if P.get('addon_delete' + s):
                        ao.status = 'N'
                        ao.save()
                        continue
                    for field in EDIT_ADDON_TEXT_FIELDS:
                        if 'addon_' + field + s in P:
                            setattr(ao, field, P['addon_' + field + s].strip())
                    ao.qty = _post_number(P.get('addon_qty' + s), 'จำนวน Add-on', True)
                    for field in EDIT_ADDON_FLOAT_FIELDS:
                        setattr(ao, field, _post_number(P.get('addon_' + field + s), 'Add-on ' + field))
                    ao.save()

                # ── add_on ใหม่ ──
                new_rows = zip(P.getlist('new_addon_course_code'), P.getlist('new_addon_order_list'),
                               P.getlist('new_addon_unit'), P.getlist('new_addon_qty'),
                               P.getlist('new_addon_rpi_price'), P.getlist('new_addon_rpi_price_discount'),
                               P.getlist('new_addon_rpi_price_result'))
                for code, name, unit, qty, price, discount, result in new_rows:
                    if not name.strip():
                        continue
                    ao = add_on.objects.create(
                        course_code=code.strip()[:255],
                        order_list=name.strip(),
                        qty=_post_number(qty, 'จำนวน Add-on ใหม่', True),
                        register_id=uid_nd,
                        unit=(unit.strip() or 'ท่าน')[:255],
                        rpi_price=_post_number(price, 'ราคา Add-on ใหม่'),
                        rpi_price_discount=_post_number(discount, 'ส่วนลด Add-on ใหม่'),
                        rpi_price_result=_post_number(result, 'ยอดรวม Add-on ใหม่'),
                        status='Y',
                        rp_id=ucon.rp_id,
                    )
                    fact_addon.objects.create(rp_id=ucon.rp_id, addon_id=ao.addon_id)
        except ValueError as e:
            messages.error(request, str(e))
            return redirect('editbill_form', rp_id=ucon.rp_id)

        messages.success(request, "แก้ไขบิลเรียบร้อย!")
        return redirect('editbill_form', rp_id=ucon.rp_id)

    # ev_vat = 1 ราคารวม VAT แล้ว, อื่นๆ = ราคายังไม่รวม VAT (ใช้คำนวณยอดอัตโนมัติในฟอร์ม)
    try:
        ev_vat = ucon.register.ev.ev_vat
    except Exception:
        ev_vat = 0

    context = {'title': defaultTitle, 'listMenuPermission': objMenu, 'data': ucon,
               'items': items, 'addons': addons, 'ev_vat': ev_vat}
    return render(request, 'finance/billing_edit_form.html', context)


def payment_pay_deposit(request):
    
    now = date.today()
    # Main
    user_id = request.user.id
    register_id = request.POST['register_id']
    rp_code_customer = request.POST['rp_code_customer']
    rp_name_customer = request.POST['rp_name_customer']
    rp_tax = request.POST['rp_tax']
    rp_name_seller = request.POST['rp_name_seller']
    rp_name_contact = request.POST['rp_name_contact']
    rp_branch = request.POST['rp_branch']
    rp_address = request.POST['rp_address']
    rp_phone = request.POST['rp_phone']
    rp_email = request.POST['rp_email']
    type_payment = 'nocan'  
    stmda = request.POST.get('stmdate')
    etc= request.POST.get('stmetc')
    bills = request.POST.getlist("selected_bills", [])
    rp_confirm_date_price = dmytoymd(
        request.POST.get("rp_confirm_date_price", now.strftime("%d/%m/%Y")))
    rp_date_delivery = dmytoymd(
        request.POST.get("rp_date_delivery", now.strftime("%d/%m/%Y")))
  
  
    user_man = request.POST.get('user_manage')  # ใช้ .get() เพื่อตรวจสอบ
    if not user_man:  # ตรวจสอบว่าคีย์ 'name' ไม่มีค่า
        user_man = 0

    if 'type_payment' in request.POST:
        type_payment = request.POST['type_payment']
    try:
        rp_quota = request.POST['rp_quota']
    except KeyError:
        rp_quota = 1

    rp_ref1 = request.POST['rp_ref1']
    rp_ref2 = request.POST['rp_ref2']
    content_main = register_main.objects.get(register_id=register_id)
    pay_type = content_main.pay_type
   
    if pay_type == 1:
        active = 1
    else:
        active = 0
    month_current = date.today().month
    year_current = date.today().year
    year_current_f = str(int(date.today().year) + 543)
    rp_doc_number = gen_rp_doc_number(pay_type)
    # Item
    rpi_code = request.POST['rpi_code']
    rpi_name = request.POST['rpi_name']
    rpi_quantity = request.POST['rpi_quantity']
    rpi_unit = request.POST['rpi_unit']
    rpi_price = request.POST['rpi_price']
    rpi_price_discount = request.POST['rpi_price_discount']
    rpi_price_total = request.POST['rpi_price_total']
    rpi_price_vat = request.POST['rpi_price_vat']
    rpi_price_result = request.POST['rpi_price_result']

    
    u = User.objects.get(id=rp_name_seller)

    content_regist = register_main.objects.get(register_id=register_id)
    content_regist.seller_id = rp_name_seller
    content_regist.orderstatus = 'Completed'
    content_regist.save()

    ev_vat = content_regist.ev.ev_vat
    # print(ev_vat)
    
    if ev_vat == 0:
        new_total = rpi_price_total
    else:
        new_total = float(rpi_price_total) - float(rpi_price_vat)
    # Crate Main
    object = register_payment.objects.create(
        rp_doc_number=rp_doc_number,
        rp_code_customer=rp_code_customer,
        rp_name_customer=rp_name_customer,
        rp_tax=rp_tax,
        rp_name_seller=u.first_name+' '+u.last_name,
        rp_name_contact=rp_name_contact,
        rp_branch=rp_branch,
        rp_address=rp_address,
        rp_phone=rp_phone,
        rp_email=rp_email,
        rp_confirm_date_price=rp_confirm_date_price,
        rp_date_delivery=rp_date_delivery,
        rp_quota=0,
        rp_ref1=rp_ref1,
        rp_ref2=rp_ref2,
        active=active,
        crt_date=dateTimeNow(),
        upd_date=dateTimeNow(),
        register_id=register_id,
        user_create=user_id,
        user_manage=user_man,
        status_bill='Y',
        commit_head=0
    )
    object.refresh_from_db()
  
    register_payment_items.objects.create(
        rpi_code=rpi_code,
        rpi_name=rpi_name,
        rpi_quantity=0,
        rpi_unit=rpi_unit,
        rpi_price=rpi_price,
        rpi_price_discount=rpi_price_discount,
        rpi_price_total=new_total,
        rpi_price_vat=rpi_price_vat,
        rpi_price_result=rpi_price_result,
        rpi_pay=rpi_price,
        rp_id=object.rp_id,
        register_id=register_id,
        vat=rpi_price_vat,
        stmdate=stmda,
        stmetc=etc,
        type_payment=type_payment
    )

    # บิลค้างชำระ: ไม่สร้างค่าคอมอัตโนมัติ ให้คนออกบิลกำหนดค่าคอมเอง (ปุ่ม "กำหนดค่าคอม" หน้า finance/overduepayment)
    # เช็คแค่กรณีบิลมัดจำได้ค่าคอมเต็มไปแล้ว -> ตั้งประเภทไว้ ไม่ต้องกำหนด (กันจ่ายซ้ำ)
    if type_payment == 'Deposit2':
        try:
            if copy_deposit_commission(register_id, object.rp_id, copy=False) != DEPOSIT_FULL_PAID:
                messages.warning(request, f"กรุณากำหนดค่าคอมของบิล {rp_doc_number}")
        except Exception as e:
            print('copy_deposit_commission error', register_id, e)

    # com = commissionstages.objects.all()
    # for coms in com:
    #     dtaf = fact_commission.objects.create( 
    #     stage_id=coms.stage_id,
    #     register_id=register_id,
    #     rpi_id=object.rp_id,
    #     status='N'
    # )   


    messages.success(request, "ทำรายการสำเร็จ !")
    # return redirect("/register/management")
    return redirect("/finance/overduepayment/" + str(register_id))




@csrf_exempt
def updatnumberscript(request):
 
    data = json.loads(request.body)
    user_id = data.get("user_id")
  
    number_receipt = data.get("number_receipt")
    rp_doc_number = data.get("rp_doc_number")
 



    check_income = register_payment.objects.get(rp_doc_number=rp_doc_number)
    check_income.number_receipt = number_receipt
    check_income.save()


    datas = {'status':200}
    return JsonResponse(datas, status=200,safe=False)




