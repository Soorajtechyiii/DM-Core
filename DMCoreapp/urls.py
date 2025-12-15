from django.urls import path,re_path
from .import views
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.views.static import serve

urlpatterns = [
   path("",views.index,name="index"),
   path('login/', views.login_view, name='login'),
   path('business-register/', views.business_register, name='business_register'),
   path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
   path('check-company-id/', views.check_company_id, name='check_company_id'),
   path('check-email/', views.check_email, name='check_email'),
   path('head-dashboard/', views.head_dashboard, name='head_dashboard'),
   path('teamlead-dashboard/', views.teamlead_dashboard, name='teamlead_dashboard'),
   path('executive-dashboard/', views.executive_dashboard, name='executive_dashboard'),
   path('data_manager-dashboard/', views.data_manager_dashboard, name='data_manager_dashboard'),
   path('telecaller-dashboard/', views.telecaller_dashboard, name='telecaller_dashboard'),
   
   path('departments/', views.departments, name='departments'),
   path('add-department/', views.add_department, name='add_department'),
   path('edit-department/<int:department_id>/', views.edit_department, name='edit_department'),
   path('delete-department/<int:department_id>/', views.delete_department, name='delete_department'),
   path('get-department-details/<int:department_id>/', views.get_department_details, name='get_department_details'),
   path('check-department-exists/', views.check_department_exists, name='check_department_exists'),

   path('designations/', views.designations, name='designations'),
   path('add-designation/', views.add_designation, name='add_designation'),
   path('edit-designation/<int:designation_id>/', views.edit_designation, name='edit_designation'),
   path('delete-designation/<int:designation_id>/', views.delete_designation, name='delete_designation'),
   path('get-designation-details/<int:designation_id>/', views.get_designation_details, name='get_designation_details'),
   path('check-designation-exists/', views.check_designation_exists, name='check_designation_exists'),

   path('login_requests/', views.login_requests, name='login_requests'),
   path('employee_register/', views.employee_register, name='employee_register'),
   path('check-company/', views.check_company, name='check_company'),
   path('get-departments/', views.get_departments, name='get_departments'),
   path('get-designations/', views.get_designations, name='get_designations'),
   path('approve_employee/<int:employee_id>/', views.approve_employee_request, name='approve_employee'),
   path('decline_employee/<int:employee_id>/', views.decline_employee_request, name='decline_employee'),
   path('check-email-employee/', views.check_email_employee, name='check_email_employee'),
   
   path('works/',views.dmh_works, name='dmh_works'),
   path('tasks/', views.task_page, name='task_page'),
   path('delete-task/<int:id>/', views.delete_task, name='delete_task'),
   path('register_client/', views.register_client, name='register_client'),
   path('clients/register/', views.add_client, name='add_client'),
   path('get-client-data/<int:id>/', views.get_client_data, name='get_client_data'),
   path('update-client/<int:id>/', views.update_client, name='update_client'),
   path('check_client_field/', views.check_client_field, name='check_client_field'),
   path('delete-client/<int:client_id>/', views.delete_client, name='delete_client'),
   path('create-work/<int:client_id>/', views.create_work, name='create_work'),
   path('registered_work/', views.registered_work, name='registered_work'),
   path('edit_work/<int:id>/', views.edit_work, name='edit_work'),
   path('delete_work/<int:work_id>/', views.delete_work, name='delete_work'),
   
   path("dm_employees_home/", views.dm_employees_home, name="dm_employees_home"),
   path('head/view-employees/', views.head_view_employees, name='head_view_employees'),
   path('head/allocate-employees/', views.head_allocate_employees, name='head_allocate_employees'),
   path('head/allocated-list/', views.head_allocated_list, name='head_allocated_list'),
   path('head/api/allocate/', views.head_api_allocate, name='head_api_allocate'),
   path('head/api/reallocate/', views.head_api_reallocate, name='head_api_reallocate'),
   path('update-employee-designation/', views.update_employee_designation, name='update_employee_designation'),
   
   path('head_myschedule/', views.head_myschedule, name='head_myschedule'),
   path('save_schedule/', views.save_schedule, name='save_schedule'),
   path("filter_today_schedule/", views.filter_today_schedule, name="filter_today_schedule"),
   path("filter_schedule_range/", views.filter_schedule_range, name="filter_schedule_range"),
   path("update-schedule-status/", views.update_schedule_status, name="update_schedule_status"),
   path("get_schedule/<int:id>/", views.get_schedule, name="get_schedule"),
   path("update_schedule/<int:id>/", views.update_schedule, name="update_schedule"),
   path("delete_schedule/<int:pk>/", views.delete_schedule, name="delete_schedule"),
   path('head_schemployee/', views.head_schemployee, name='head_schemployee'),
   path('save_employee_schedule/', views.save_employee_schedule, name='save_employee_schedule'),
   path("filter_emptoday_schedule/", views.filter_emptoday_schedule, name="filter_emptoday_schedule"),
   path("filter_emp_schedule/", views.filter_emp_schedule, name="filter_emp_schedule"),
   path("get_empschedule/<int:id>/", views.get_empschedule, name="get_empschedule"),
   path("update_empschedule/<int:id>/", views.update_empschedule, name="update_empschedule"),
   path('head_schefilter/', views.head_schefilter, name='head_schefilter'),
   path("filter_schedules/", views.filter_schedules, name="filter_schedules"),
   path('head_myleave/', views.head_myleave, name='head_myleave'),
   path("save-leave/", views.save_leave, name="save_leave"),
   path('head_leaverequest/', views.head_leaverequest, name='head_leaverequest'),
   path("update-leave-status/", views.update_leave_status, name="update_leave_status"),


   # my works
   path("admin_employees/",views.admin_employees,name="admin_employees"),
   path("employee_views/",views.employee_views,name="employee_views"),
   path('edit_employee/',views.edit_employee,name='edit_employee'),
   path('resigned/',views.resigned,name="resigned"),
   path('update_employee/', views.update_employee, name='update_employee'),
   path('re_approve/',views.re_approve,name='re_approve'),
   path('allocated_lists',views.allocated_lists,name='allocated_lists'),
   path('employee_leaves',views.employee_leaves,name='employee_leaves'),



   
   re_path(r'^static/(?P<path>.*)$', serve,{'document_root': settings.STATIC_ROOT}),
   

]
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)