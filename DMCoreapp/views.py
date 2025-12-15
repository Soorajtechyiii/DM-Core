from django.shortcuts import render
from .models import *
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from django.shortcuts import render,get_object_or_404
from datetime import datetime
from DMCoreapp.models import LogRegister_Details, EmployeeRegister_Details
from django.db import transaction, models
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db import models
from django.http import HttpResponse
from datetime import date
from datetime import datetime



# Create your views here.


def index(request):
    return render(request,'index.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        try:
            user = LogRegister_Details.objects.get(
                log_username=username, 
                log_password=password
            )

            if not user.active_status:
                messages.error(request, 'Your account is pending approval. Please wait for admin approval.')
                return render(request, 'login.html')
            
            # ---------------------- ADMIN LOGIN ----------------------
            if user.position == 'Admin':
                request.session['user_id'] = user.id
                request.session['username'] = user.log_username
                request.session['position'] = 'Admin'
                request.session['is_authenticated'] = True
                
                try:
                    business = BusinessRegister_Details.objects.get(login=user)
                    request.session['company_name'] = business.company_name
                    request.session['owner_fname'] = business.owner_fname
                    request.session['owner_lname'] = business.owner_lname
                except BusinessRegister_Details.DoesNotExist:
                    messages.error(request, 'Business details not found')
                    return render(request, 'login.html')
                
                return redirect('admin_dashboard')

            # ---------------------- EMPLOYEE LOGIN ----------------------
            else:
                try:
                    employee = EmployeeRegister_Details.objects.get(login=user)

                    if employee.active_status != 'Approved':
                        messages.error(request, 'Your account is pending approval. Please wait for admin approval.')
                        return render(request, 'login.html')

                    # IMPORTANT FIX: Read live role from designation table
                    actual_role = employee.designation.dashboard_id

                    # Set all sessions using actual_role, not user.position
                    request.session['user_id'] = user.id
                    request.session['username'] = user.log_username
                    request.session['position'] = actual_role
                    request.session['is_authenticated'] = True
                    request.session['employee_id'] = employee.id
                    request.session['employee_name'] = employee.name
                    request.session['company_id'] = employee.company.id

                    # Redirect dynamically using new designation
                    if actual_role == 'Digital_Marketing_Head':
                        return redirect('head_dashboard')
                    elif actual_role == 'Team_Lead':
                        return redirect('teamlead_dashboard')
                    elif actual_role == 'Executive':
                        return redirect('executive_dashboard')
                    elif actual_role == 'Data_Manager':
                        return redirect('data_manager_dashboard')
                    elif actual_role == 'Telecaller':
                        return redirect('telecaller_dashboard')
                    else:
                        messages.error(request, 'No dashboard available for your role')
                        return render(request, 'login.html')
                        
                except EmployeeRegister_Details.DoesNotExist:
                    messages.error(request, 'Employee details not found')
                
        except LogRegister_Details.DoesNotExist:
            messages.error(request, 'Invalid username or password')
    
    return render(request, 'login.html')

def business_register(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        company_name = request.POST.get('company_name')
        company_id = request.POST.get('company_id')
        contact_number = request.POST.get('contact_number')
        email = request.POST.get('email')
        location = request.POST.get('location')
        website = request.POST.get('website')
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not all([first_name, last_name, company_name, company_id, contact_number, email, location, username, password]):
            messages.error(request, 'Please fill all required fields')
            return render(request, 'business_register.html')
        
        if LogRegister_Details.objects.filter(log_username=username).exists():
            messages.error(request, 'Username already exists')
            return render(request, 'business_register.html')
        
        if BusinessRegister_Details.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered')
            return render(request, 'business_register.html')
        
        if BusinessRegister_Details.objects.filter(company_code=company_id).exists():
            messages.error(request, 'Company ID already exists')
            return render(request, 'business_register.html')
        
        password_requirements = {
            'length': len(password) >= 8,
            'uppercase': any(c.isupper() for c in password),
            'lowercase': any(c.islower() for c in password),
            'digit': any(c.isdigit() for c in password),
            'special': any(not c.isalnum() for c in password)
        }
        
        if not all(password_requirements.values()):
            messages.error(request, 'Password must contain at least 8 characters, one uppercase letter, one lowercase letter, one digit, and one special character')
            return render(request, 'business_register.html')
        
        try:
            login_record = LogRegister_Details(
                log_username=username,
                log_password=password,
                position='Admin',
                is_staff=True,
                active_status=True
            )
            login_record.save()
            
            business_record = BusinessRegister_Details(
                login=login_record,
                owner_fname=first_name,
                owner_lname=last_name,
                company_name=company_name,
                company_code=company_id,
                contact_number=contact_number,
                email=email,
                website=website or '',
                location=location,
                active_status=True
            )
            business_record.save()
            
            messages.success(request, 'Registration successful! You can now login.')
            return redirect('login')
            
        except Exception as e:
            messages.error(request, f'Registration failed: {str(e)}')
    
    return render(request, 'business_register.html')

def admin_dashboard(request):
    
    user_id = request.session.get('user_id')
    username = request.session.get('username')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        business = BusinessRegister_Details.objects.get(login=user)
        
        context = {
            'user': user,
            'business': business,
            'owner_full_name': f"{business.owner_fname} {business.owner_lname}",
            'company_name': business.company_name,
            'login_requests_urls': ['login_requests', 'login_requests_detail'],
            'departments_urls': ['departments', 'department_detail', 'add_department'],
            'designations_urls': ['designations', 'designation_detail', 'add_designation'],
            'employees_urls': ['employees', 'employee_detail', 'add_employee'],
            'data_bank_urls': ['data_bank', 'data_detail', 'add_data'],
        }
        
        return render(request, 'admin_dashboard.html', context)
        
    except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
        messages.error(request, 'User or business details not found')
        return redirect('login')
    
@csrf_exempt
def check_company_id(request):
    company_id = request.GET.get('company_id', '').strip()
    
    if not company_id:
        return JsonResponse({'exists': False})

    exists = BusinessRegister_Details.objects.filter(company_code=company_id).exists()
    
    return JsonResponse({'exists': exists})

@csrf_exempt
def check_email(request):
    email = request.GET.get('email', '').strip()
    
    if not email:
        return JsonResponse({'exists': False})

    exists = BusinessRegister_Details.objects.filter(email=email).exists()
    
    return JsonResponse({'exists': exists})


def head_dashboard(request):
    user_id = request.session.get('user_id')
    
    if not user_id or request.session.get('position') != 'Digital_Marketing_Head':
        return redirect('login')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        employee = EmployeeRegister_Details.objects.get(login=user)
        
        context = {
            'head_name': employee.name,  
            'employee': employee,
            'user': user
        }
        
        return render(request, 'head_dashboard.html', context)
        
    except (LogRegister_Details.DoesNotExist, EmployeeRegister_Details.DoesNotExist):
        messages.error(request, 'Employee details not found')
        return redirect('login')

def teamlead_dashboard(request):
    user_id = request.session.get('user_id')
    
    if not user_id or request.session.get('position') != 'Team_Lead':
        return redirect('login')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        employee = EmployeeRegister_Details.objects.get(login=user)
        
        context = {
            'teamlead_name': employee.name,
            'employee': employee,
            'user': user
        }
        
        return render(request, 'teamlead_dashboard.html', context)
        
    except (LogRegister_Details.DoesNotExist, EmployeeRegister_Details.DoesNotExist):
        messages.error(request, 'Employee details not found')
        return redirect('login')

def executive_dashboard(request):
    user_id = request.session.get('user_id')
    
    if not user_id or request.session.get('position') != 'Executive':
        return redirect('login')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        employee = EmployeeRegister_Details.objects.get(login=user)
        
        context = {
            'executive_name': employee.name,
            'employee': employee,
            'user': user
        }
        
        return render(request, 'executive_dashboard.html', context)
        
    except (LogRegister_Details.DoesNotExist, EmployeeRegister_Details.DoesNotExist):
        messages.error(request, 'Employee details not found')
        return redirect('login')

def data_manager_dashboard(request):
    user_id = request.session.get('user_id')
    
    if not user_id or request.session.get('position') != 'Data_Manager':
        return redirect('login')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        employee = EmployeeRegister_Details.objects.get(login=user)
        
        context = {
            'datamanager_name': employee.name,
            'employee': employee,
            'user': user
        }
        
        return render(request, 'data_manager_dashboard.html', context)
        
    except (LogRegister_Details.DoesNotExist, EmployeeRegister_Details.DoesNotExist):
        messages.error(request, 'Employee details not found')
        return redirect('login')

def telecaller_dashboard(request):
    user_id = request.session.get('user_id')
    
    if not user_id or request.session.get('position') != 'Telecaller':
        return redirect('login')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        employee = EmployeeRegister_Details.objects.get(login=user)
        
        context = {
            'telecaller_name': employee.name,
            'employee': employee,
            'user': user
        }
        
        return render(request, 'telecaller_dashboard.html', context)
        
    except (LogRegister_Details.DoesNotExist, EmployeeRegister_Details.DoesNotExist):
        messages.error(request, 'Employee details not found')
        return redirect('login')
    
def departments(request):
    user_id = request.session.get('user_id')
    username = request.session.get('username')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        business = BusinessRegister_Details.objects.get(login=user)
        
        departments = DepartmentRegister_Details.objects.filter(business=business).order_by('created_at')
        
        context = {
            'user': user,
            'business': business,
            'owner_full_name': f"{business.owner_fname} {business.owner_lname}",
            'company_name': business.company_name,
            'departments': departments,
            'login_requests_urls': ['login_requests', 'login_requests_detail'],
            'departments_urls': ['departments', 'department_detail', 'add_department'],
            'designations_urls': ['designations', 'designation_detail', 'add_designation'],
            'employees_urls': ['employees', 'employee_detail', 'add_employee'],
            'data_bank_urls': ['data_bank', 'data_detail', 'add_data'],
        }
        
        return render(request, 'departments.html', context)
        
    except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
        messages.error(request, 'User or business details not found')
        return redirect('login')
    
def add_department(request):
    if request.method == 'POST':
        user_id = request.session.get('user_id')
        
        try:
            user = LogRegister_Details.objects.get(id=user_id)
            business = BusinessRegister_Details.objects.get(login=user)
            
            department_name = request.POST.get('departmentName')
            department_description = request.POST.get('departmentDescription')
            
            if not department_name:
                messages.error(request, 'Department name is required')
                return redirect('departments')
            
            if DepartmentRegister_Details.objects.filter(business=business, name=department_name).exists():
                messages.error(request, 'Department with this name already exists')
                return redirect('departments')
            
            department = DepartmentRegister_Details(
                business=business,
                name=department_name,
                description=department_description or '',
                active_status=True
            )
            department.save()
            
            # messages.success(request, 'Department added successfully!')
            return redirect('departments')
            
        except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
            messages.error(request, 'User or business details not found')
            return redirect('login')
    
    return redirect('departments')

def edit_department(request, department_id):
    if request.method == 'POST':
        user_id = request.session.get('user_id')
        
        try:
            user = LogRegister_Details.objects.get(id=user_id)
            business = BusinessRegister_Details.objects.get(login=user)
            
            department = get_object_or_404(DepartmentRegister_Details, id=department_id, business=business)
            
            department_name = request.POST.get('departmentName')
            department_description = request.POST.get('departmentDescription')
            
            if not department_name:
                messages.error(request, 'Department name is required')
                return redirect('departments')
            
            if DepartmentRegister_Details.objects.filter(business=business, name=department_name).exclude(id=department_id).exists():
                messages.error(request, 'Department with this name already exists')
                return redirect('departments')
            
            department.name = department_name
            department.description = department_description or ''
            department.save()
            
            # messages.success(request, 'Department updated successfully!')
            return redirect('departments')
            
        except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
            messages.error(request, 'User or business details not found')
            return redirect('login')
    
    return redirect('departments')

def delete_department(request, department_id):
    if request.method == 'POST':
        user_id = request.session.get('user_id')
        
        try:
            user = LogRegister_Details.objects.get(id=user_id)
            business = BusinessRegister_Details.objects.get(login=user)
            
            department = get_object_or_404(DepartmentRegister_Details, id=department_id, business=business)
            department_name = department.name
            department.delete()
            
            # messages.success(request, f'Department "{department_name}" deleted successfully!')
            return redirect('departments')
            
        except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
            messages.error(request, 'User or business details not found')
            return redirect('login')
    
    return redirect('departments')

def get_department_details(request, department_id):
    user_id = request.session.get('user_id')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        business = BusinessRegister_Details.objects.get(login=user)
        
        department = get_object_or_404(DepartmentRegister_Details, id=department_id, business=business)
        
        department_data = {
            'id': department.id,
            'name': department.name,
            'description': department.description,
            'active_status': department.active_status,
            'created_at': department.created_at.strftime('%b. %d, %Y') if department.created_at else 'N/A'
        }
        
        return JsonResponse(department_data)
        
    except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
        return JsonResponse({'error': 'User or business details not found'}, status=404)
    
def check_department_exists(request):
    if request.method == 'POST':
        user_id = request.session.get('user_id')
        
        try:
            user = LogRegister_Details.objects.get(id=user_id)
            business = BusinessRegister_Details.objects.get(login=user)
            
            data = json.loads(request.body)
            department_name = data.get('departmentName', '').strip()
            exclude_id = data.get('excludeId') 
            
            if not department_name:
                return JsonResponse({'exists': False, 'message': ''})
            
            query = DepartmentRegister_Details.objects.filter(
                business=business, 
                name__iexact=department_name  
            )

            if exclude_id:
                query = query.exclude(id=exclude_id)
            exists = query.exists()
            
            if exists:
                return JsonResponse({
                    'exists': True, 
                    'message': f'Department "{department_name}" already exists in your company.'
                })
            else:
                return JsonResponse({
                    'exists': False, 
                })
                
        except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
            print("User or business not found")  
            return JsonResponse({'error': 'User or business details not found'}, status=404)
        except Exception as e:
            print(f"Error: {e}")  
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid request method'}, status=400)
    
def designations(request):
    user_id = request.session.get('user_id')
    username = request.session.get('username')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        business = BusinessRegister_Details.objects.get(login=user)
        
        departments = DepartmentRegister_Details.objects.filter(business=business, active_status=True)
        
        designations = DesignationRegister_Details.objects.filter(
            business=business
        ).select_related('department').order_by('department__name', 'name')
        
        departments_with_designations = []
        for department in departments:
            dept_designations = designations.filter(department=department)
            if dept_designations.exists():
                departments_with_designations.append({
                    'department': department,
                    'designations': dept_designations
                })
        
        context = {
            'user': user,
            'business': business,
            'owner_full_name': f"{business.owner_fname} {business.owner_lname}",
            'company_name': business.company_name,
            'departments': departments,
            'departments_with_designations': departments_with_designations,
            'login_requests_urls': ['login_requests', 'login_requests_detail'],
            'departments_urls': ['departments', 'department_detail', 'add_department'],
            'designations_urls': ['designations', 'designation_detail', 'add_designation'],
            'employees_urls': ['employees', 'employee_detail', 'add_employee'],
            'data_bank_urls': ['data_bank', 'data_detail', 'add_data'],
        }
        
        return render(request, 'designations.html', context)
        
    except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
        messages.error(request, 'User or business details not found')
        return redirect('login')
    
def add_designation(request):
    if request.method == 'POST':
        user_id = request.session.get('user_id')
        
        try:
            user = LogRegister_Details.objects.get(id=user_id)
            business = BusinessRegister_Details.objects.get(login=user)
            
            department_id = request.POST.get('departmentSelect')
            dashboard_id = request.POST.get('dashboardSelect')
            designation_name = request.POST.get('designationSelect')
            designation_description = request.POST.get('designationDescription')
            
            if not all([department_id, dashboard_id, designation_name]):
                messages.error(request, 'All fields except description are required')
                return redirect('designations')
            
            department = get_object_or_404(DepartmentRegister_Details, id=department_id, business=business)
            
            if DesignationRegister_Details.objects.filter(
                business=business,
                department=department,
                name=designation_name
            ).exists():
                messages.error(request, f'Designation "{designation_name}" already exists in {department.name} department')
                return redirect('designations')
            
            designation = DesignationRegister_Details(
                business=business,
                department=department,
                dashboard_id=dashboard_id,
                name=designation_name,
                description=designation_description or '',
                active_status=True
            )
            designation.save()
            
            # messages.success(request, 'Designation added successfully!')
            return redirect('designations')
            
        except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
            messages.error(request, 'User or business details not found')
            return redirect('login')
        except DepartmentRegister_Details.DoesNotExist:
            messages.error(request, 'Department not found')
            return redirect('designations')
    
    return redirect('designations')

def edit_designation(request, designation_id):
    if request.method == 'POST':
        user_id = request.session.get('user_id')
        
        try:
            user = LogRegister_Details.objects.get(id=user_id)
            business = BusinessRegister_Details.objects.get(login=user)
            
            designation = get_object_or_404(DesignationRegister_Details, id=designation_id, business=business)
            
            department_id = request.POST.get('departmentSelect')
            dashboard_id = request.POST.get('dashboardSelect')
            designation_name = request.POST.get('designationSelect')
            designation_description = request.POST.get('designationDescription')
            
            if not all([department_id, dashboard_id, designation_name]):
                messages.error(request, 'All fields except description are required')
                return redirect('designations')
            
            department = get_object_or_404(DepartmentRegister_Details, id=department_id, business=business)
            
            if DesignationRegister_Details.objects.filter(
                business=business,
                department=department,
                name=designation_name
            ).exclude(id=designation_id).exists():
                messages.error(request, f'Designation "{designation_name}" already exists in {department.name} department')
                return redirect('designations')
            
            designation.department = department
            designation.dashboard_id = dashboard_id
            designation.name = designation_name
            designation.description = designation_description or ''
            designation.save()
            
            # messages.success(request, 'Designation updated successfully!')
            return redirect('designations')
            
        except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
            messages.error(request, 'User or business details not found')
            return redirect('login')
        except DepartmentRegister_Details.DoesNotExist:
            messages.error(request, 'Department not found')
            return redirect('designations')
    
    return redirect('designations')

def delete_designation(request, designation_id):
    if request.method == 'POST':
        user_id = request.session.get('user_id')
        
        try:
            user = LogRegister_Details.objects.get(id=user_id)
            business = BusinessRegister_Details.objects.get(login=user)
            
            designation = get_object_or_404(DesignationRegister_Details, id=designation_id, business=business)
            designation_name = designation.name
            department_name = designation.department.name
            designation.delete()
            
            # messages.success(request, f'Designation "{designation_name}" from "{department_name}" department deleted successfully!')
            return redirect('designations')
            
        except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
            messages.error(request, 'User or business details not found')
            return redirect('login')
    
    return redirect('designations')

def get_designation_details(request, designation_id):
    user_id = request.session.get('user_id')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        business = BusinessRegister_Details.objects.get(login=user)
        
        designation = get_object_or_404(DesignationRegister_Details, id=designation_id, business=business)
        
        designation_data = {
            'id': designation.id,
            'department_id': designation.department.id,
            'dashboard_id': designation.dashboard_id,
            'name': designation.name,
            'description': designation.description,
            'active_status': designation.active_status,
            'created_at': designation.created_at.strftime('%b. %d, %Y') if designation.created_at else 'N/A'
        }
        
        return JsonResponse(designation_data)
        
    except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
        return JsonResponse({'error': 'User or business details not found'}, status=404)

@csrf_exempt
def check_designation_exists(request):
    if request.method == 'POST':
        user_id = request.session.get('user_id')
        
        try:
            user = LogRegister_Details.objects.get(id=user_id)
            business = BusinessRegister_Details.objects.get(login=user)
            
            data = json.loads(request.body)
            department_id = data.get('departmentId')
            designation_name = data.get('designationName', '').strip()
            exclude_id = data.get('excludeId')  
            
            if not department_id or not designation_name:
                return JsonResponse({'exists': False, 'message': ''})
            
            department = get_object_or_404(DepartmentRegister_Details, id=department_id, business=business)
            
            query = DesignationRegister_Details.objects.filter(
                business=business,
                department=department,
                name__iexact=designation_name
            )
            
            if exclude_id:
                query = query.exclude(id=exclude_id)
            
            exists = query.exists()
            
            if exists:
                return JsonResponse({
                    'exists': True, 
                    'message': f'Designation "{designation_name}" already exists in {department.name} department.'
                })
            else:
                return JsonResponse({
                    'exists': False,
                })
                
        except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
            return JsonResponse({'error': 'User or business details not found'}, status=404)
        except DepartmentRegister_Details.DoesNotExist:
            return JsonResponse({'error': 'Department not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid request method'}, status=400)

def login_requests(request):
    user_id = request.session.get('user_id')
    username = request.session.get('username')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        business = BusinessRegister_Details.objects.get(login=user)
        
        pending_employees = EmployeeRegister_Details.objects.filter(
            company=business,  
            active_status='Pending'
        ).select_related('company', 'department', 'designation', 'login')
        
        context = {
            'user': user,
            'business': business,
            'owner_full_name': f"{business.owner_fname} {business.owner_lname}",
            'company_name': business.company_name,
            'pending_employees': pending_employees,
            'login_requests_urls': ['login_requests', 'login_requests_detail'],
            'departments_urls': ['departments', 'department_detail', 'add_department'],
            'designations_urls': ['designations', 'designation_detail', 'add_designation'],
            'employees_urls': ['employees', 'employee_detail', 'add_employee'],
            'data_bank_urls': ['data_bank', 'data_detail', 'add_data'],
        }
        
        return render(request, 'login_requests.html', context)
        
    except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
        messages.error(request, 'User or business details not found')
        return redirect('login')
    
def check_company(request):
    company_id = request.GET.get('company_id', '').strip()
    exists = BusinessRegister_Details.objects.filter(company_code=company_id, active_status=True).exists()
    return JsonResponse({'exists': exists})

def get_departments(request):
    company_id = request.GET.get('company_id', '').strip()
    departments = []
    
    try:
        company = BusinessRegister_Details.objects.get(company_code=company_id, active_status=True)
        dept_objs = DepartmentRegister_Details.objects.filter(business=company, active_status=True)
        departments = [{'id': dept.id, 'name': dept.name} for dept in dept_objs]
    except BusinessRegister_Details.DoesNotExist:
        pass
    
    return JsonResponse({'departments': departments})

def get_designations(request):
    company_id = request.GET.get('company_id', '').strip()
    department_id = request.GET.get('department_id', '').strip()
    designations = []
    
    try:
        company = BusinessRegister_Details.objects.get(company_code=company_id, active_status=True)
        department = DepartmentRegister_Details.objects.get(id=department_id, business=company, active_status=True)
        designation_objs = DesignationRegister_Details.objects.filter(
            business=company, 
            department=department, 
            active_status=True
        )
        designations = [{'id': desig.id, 'name': desig.name} for desig in designation_objs]
    except (BusinessRegister_Details.DoesNotExist, DepartmentRegister_Details.DoesNotExist):
        pass
    
    return JsonResponse({'designations': designations})

def employee_register(request):
    if request.method == 'POST':
        company_id = request.POST.get('company_id')
        department_id = request.POST.get('department')
        designation_id = request.POST.get('designation')
        employee_name = request.POST.get('employee_name')
        contact_number = request.POST.get('contact_number')
        email = request.POST.get('email')
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        try:
            company = BusinessRegister_Details.objects.get(company_code=company_id, active_status=True)
            
            department = DepartmentRegister_Details.objects.get(id=department_id, business=company, active_status=True)
            
            designation = DesignationRegister_Details.objects.get(id=designation_id, business=company, department=department, active_status=True)
            
            if EmployeeRegister_Details.objects.filter(email=email).exists():
                messages.error(request, 'Email already registered')
                return render(request, 'employee_register.html')
            
            if LogRegister_Details.objects.filter(log_username=username).exists():
                messages.error(request, 'Username already exists')
                return render(request, 'employee_register.html')
            
            password_requirements = {
                'length': len(password) >= 8,
                'uppercase': any(c.isupper() for c in password),
                'digit': any(c.isdigit() for c in password),
                'special': any(not c.isalnum() for c in password)
            }
            
            if not all(password_requirements.values()):
                messages.error(request, 'Password must contain at least 8 characters, one uppercase letter, one digit, and one special character')
                return render(request, 'employee_register.html')
            
            login_record = LogRegister_Details(
                log_username=username,
                log_password=password,
                position=designation.dashboard_id,  
                is_staff=False,
                active_status=False  
            )
            login_record.save()
            
            employee_count = EmployeeRegister_Details.objects.filter(company=company).count()
            employee_code = f"EMP{employee_count + 1:03d}"
            
            employee_record = EmployeeRegister_Details(
                login=login_record,
                company=company,
                department=department,
                designation=designation,
                name=employee_name,
                employee_code=employee_code,
                contact_number=contact_number,
                email=email,
                active_status='Pending',  
                verification_status=False
            )
            employee_record.save()
            
            messages.success(request, 'Registration request submitted successfully! Please wait for admin approval.', extra_tags='registration_success')
            return redirect('login')
            
        except BusinessRegister_Details.DoesNotExist:
            messages.error(request, 'Invalid company ID')
        except DepartmentRegister_Details.DoesNotExist:
            messages.error(request, 'Invalid department')
        except DesignationRegister_Details.DoesNotExist:
            messages.error(request, 'Invalid designation')
        except Exception as e:
            messages.error(request, f'Registration failed: {str(e)}')
    
    return render(request, 'employee_register.html')

def approve_employee_request(request, employee_id):
    if request.method == 'POST':
        try:
            user_id = request.session.get('user_id')
            admin_business = BusinessRegister_Details.objects.get(login_id=user_id)
            
            employee = EmployeeRegister_Details.objects.get(
                id=employee_id,
                company=admin_business  
            )

            employee.active_status = 'Approved'
            employee.verification_status = True
            employee.save()
            
            login_record = employee.login
            login_record.active_status = True
            login_record.save()
            
            
        except EmployeeRegister_Details.DoesNotExist:
            messages.error(request, 'Employee not found or you do not have permission to approve this employee')
        except BusinessRegister_Details.DoesNotExist:
            messages.error(request, 'Business details not found')
        except Exception as e:
            messages.error(request, f'Approval failed: {str(e)}')
    
    return redirect('login_requests')

def decline_employee_request(request, employee_id):
    if request.method == 'POST':
        try:
            user_id = request.session.get('user_id')
            admin_business = BusinessRegister_Details.objects.get(login_id=user_id)
            
            employee = EmployeeRegister_Details.objects.get(
                id=employee_id,
                company=admin_business  
            )
            
            employee_name = employee.name
            login_record = employee.login
            
            employee.delete()
            login_record.delete()
            
        except EmployeeRegister_Details.DoesNotExist:
            messages.error(request, 'Employee not found or you do not have permission to decline this employee')
        except BusinessRegister_Details.DoesNotExist:
            messages.error(request, 'Business details not found')
        except Exception as e:
            messages.error(request, f'Decline failed: {str(e)}')
    
    return redirect('login_requests')

@csrf_exempt
def check_email_employee(request):
    email = request.GET.get('email', '').strip()
    
    if not email:
        return JsonResponse({'exists': False})

    exists = EmployeeRegister_Details.objects.filter(email=email).exists()
    
    return JsonResponse({'exists': exists})
    
def dmh_works(request):
    user_id = request.session.get('user_id')
    
    if not user_id or request.session.get('position') != 'Digital_Marketing_Head':
        return redirect('login')
    
    try:
        user = LogRegister_Details.objects.get(id=user_id)
        employee = EmployeeRegister_Details.objects.get(login=user)
        
        context = {
            'head_name': employee.name,  
            'employee': employee,
            'user': user
        }
        
        return render(request, 'dmh_works.html', context)
        
    except (LogRegister_Details.DoesNotExist, EmployeeRegister_Details.DoesNotExist):
        messages.error(request, 'Employee details not found')
        return redirect('login')

def task_page(request):
    user_id = request.session.get('user_id')
    if not user_id or request.session.get('position') != 'Digital_Marketing_Head':
        return redirect('login')

    user = LogRegister_Details.objects.filter(id=user_id).first()
    employee = EmployeeRegister_Details.objects.filter(login=user).first()

    if not user or not employee:
        messages.error(request, 'Employee details not found')
        return redirect('login')

    # Fetch the correct company id from session
    comp_taskid = request.session.get('company_id')

    if request.method == "POST":
        task_id = request.POST.get("task_id")
        task_name = request.POST.get("task_name")
        task_description = request.POST.get("task_description")

        if task_id:  # If editing
            task = Work_Task.objects.get(id=task_id)
            task.task_name = task_name
            task.task_description = task_description
            task.save()
        else:  # If adding
            Work_Task.objects.create(
                task_name=task_name,
                task_description=task_description,
                comp_taskid_id=comp_taskid,  
            )
        messages.success(request, "Task added successfully!")
        return redirect('task_page')

    tasks = Work_Task.objects.filter(comp_taskid_id=comp_taskid).order_by('id')
    
    # If no tasks exist, create a default one
    if not tasks.exists():
        Work_Task.objects.create(
            task_name="Lead Collection",
            task_description="Effiecient Lead Collection is the corner stone of successful business growth",
            comp_taskid_id=comp_taskid
        )
        tasks = Work_Task.objects.filter(comp_taskid_id=comp_taskid).order_by('id')

    context = {
        'head_name': employee.name,
        'employee': employee,
        'user': user,
        'tasks': tasks,
    }

    return render(request, "task.html", context)

def delete_task(request, id):
    try:
        task = Work_Task.objects.get(id=id)
        task.delete()
        messages.success(request, "Task deleted successfully!")
    except Work_Task.DoesNotExist:
        messages.error(request, "Task not found!")
    return redirect('task_page')

def register_client(request):
    user_id = request.session.get('user_id')
    if not user_id or request.session.get('position') != 'Digital_Marketing_Head':
        return redirect('login')

    user = LogRegister_Details.objects.filter(id=user_id).first()
    employee = EmployeeRegister_Details.objects.filter(login=user).first()

    if not user or not employee:
        messages.error(request, 'Employee details not found')
        return redirect('login')

    comp_id = employee.company.id if employee.company else None

    clients = ClientRegister.objects.filter(compId_id=comp_id).order_by('-id')
    tasks = Work_Task.objects.filter(comp_taskid_id=comp_id).order_by('id')

    context = {
        'head_name': employee.name,
        'employee': employee,
        'user': user,
        'clients': clients,
        'tasks': tasks,
    }

    return render(request, "register_client.html", context)

def add_client(request):
    if request.method == "POST":
        try:
            # Get the logged-in employee
            user_id = request.session.get('user_id')
            employee = EmployeeRegister_Details.objects.filter(login_id=user_id).first()

            if not employee or not employee.company:
                return JsonResponse({'status': 'error', 'message': 'Employee or company not found'}, status=400)

            company = employee.company

            # Create the client
            client = ClientRegister(
                compId=company,  # directly assign the company object
                client_name=request.POST.get('client_name'),
                client_email_primary=request.POST.get('client_email_primary'),
                client_email_alter=request.POST.get('client_email_alter'),
                client_phone=request.POST.get('client_phone'),
                client_phone_alter=request.POST.get('client_phone_alter'),
                client_address1=request.POST.get('client_address1'),
                client_address2=request.POST.get('client_address2'),
                client_address3=request.POST.get('client_address3'),
                client_place=request.POST.get('client_place'),
                client_district=request.POST.get('client_district'),
                client_state=request.POST.get('client_state'),
                client_profile=request.FILES.get('client_profile'),

                client_bussiness_name=request.POST.get('client_bussiness_name'),
                client_bussiness_email_primary=request.POST.get('client_bussiness_email_primary'),
                client_bussiness_email_alter=request.POST.get('client_bussiness_email_alter'),
                client_bussiness_phone=request.POST.get('client_bussiness_phone'),
                client_bussiness_phone_alter=request.POST.get('client_bussiness_phone_alter'),
                client_bussiness_website=request.POST.get('client_bussiness_website'),
                client_bussiness_address1=request.POST.get('client_bussiness_address1'),
                client_bussiness_address2=request.POST.get('client_bussiness_address2'),
                client_bussiness_address3=request.POST.get('client_bussiness_address3'),
                client_bussiness_place=request.POST.get('client_bussiness_place'),
                client_bussiness_district=request.POST.get('client_bussiness_district'),
                client_bussiness_state=request.POST.get('client_bussiness_state'),
                client_bussiness_files=request.FILES.get('client_bussiness_files'),
                bussiness_logo=request.FILES.get('bussiness_logo'),
                more_description=request.POST.get('more_description')
            )
            client.save()

            return JsonResponse({'status': 'success', 'message': 'Client registered successfully'})

        except Exception as e:
            print("Error in add_client:", e)
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)

def get_client_data(request, id):
    client = ClientRegister.objects.get(id=id)
    data = {
        "client_name": client.client_name,
        "client_email": client.client_email_primary,
        "client_alt_email": client.client_email_alter,
        "client_phone": client.client_phone,
        "client_alt_phone": client.client_phone_alter,
        "client_address1": client.client_address1,
        "client_address2": client.client_address2,
        "client_address3": client.client_address3,
        "client_place": client.client_place,
        "client_district": client.client_district,
        "client_state": client.client_state,
        "client_profile": client.client_profile.url if client.client_profile else "",

        "business_name": client.client_bussiness_name,
        "business_email": client.client_bussiness_email_primary,
        "business_alt_email": client.client_bussiness_email_alter,
        "business_phone": client.client_bussiness_phone,
        "business_alt_phone": client.client_bussiness_phone_alter,
        "business_website": client.client_bussiness_website,
        "business_address1": client.client_bussiness_address1,
        "business_address2": client.client_bussiness_address2,
        "business_address3": client.client_bussiness_address3,
        "business_place": client.client_bussiness_place,
        "business_district": client.client_bussiness_district,
        "business_state": client.client_bussiness_state,
        "more_about": client.more_description,
        "business_logo" : client.bussiness_logo.url if client.bussiness_logo else "",
        "business_file" : client.client_bussiness_files.url if client.client_bussiness_files else ""
    }
    return JsonResponse(data)

def update_client(request, id):
    client = ClientRegister.objects.get(id=id)

    if request.method == "POST":
        client.client_name = request.POST.get("client_name")
        client.client_email_primary = request.POST.get("client_email")
        client.client_email_alter = request.POST.get("client_alt_email")
        client.client_phone = request.POST.get("client_phone")
        client.client_phone_alter = request.POST.get("client_alt_phone")
        client.client_address1 = request.POST.get("client_address1")
        client.client_address2 = request.POST.get("client_address2")
        client.client_address3 = request.POST.get("client_address3")
        client.client_place = request.POST.get("client_place")
        client.client_district = request.POST.get("client_district")
        client.client_state = request.POST.get("client_state")

        client.client_bussiness_name = request.POST.get("business_name")
        client.client_bussiness_email_primary = request.POST.get("business_email")
        client.client_bussiness_email_alter = request.POST.get("business_alt_email")
        client.client_bussiness_phone = request.POST.get("business_phone")
        client.client_bussiness_phone_alter = request.POST.get("business_alt_phone")
        client.client_bussiness_website = request.POST.get("business_website")
        client.client_bussiness_address1 = request.POST.get("business_address1")
        client.client_bussiness_address2 = request.POST.get("business_address2")
        client.client_bussiness_address3 = request.POST.get("business_address3")
        client.client_bussiness_place = request.POST.get("business_place")
        client.client_bussiness_district = request.POST.get("business_district")
        client.client_bussiness_state = request.POST.get("business_state")

        client.more_description = request.POST.get("more_about")

        # File Handling
        if request.FILES.get("business_logo"):
            client.bussiness_logo = request.FILES["business_logo"]  # Correct field
        if request.FILES.get("client_profile"):
            client.client_profile = request.FILES["client_profile"]

        client.save()
        return JsonResponse({"status": "success"})

    return JsonResponse({"status": "invalid request"}, status=400)

def check_client_field(request):
    value = request.GET.get("value", "").strip()
    field_type = request.GET.get("type", "").strip()  # "email", "phone", or "website"
    client_id = request.GET.get("client_id")  # optional, only for edit modal

    qs = ClientRegister.objects.all()
    if client_id:
        qs = qs.exclude(id=client_id)  # ignore current client when editing

    exists = False

    if field_type == "email":
        exists = (
            qs.filter(client_email_primary=value).exists() or
            qs.filter(client_email_alter=value).exists() or
            qs.filter(client_bussiness_email_primary=value).exists() or
            qs.filter(client_bussiness_email_alter=value).exists()
        )
    elif field_type == "phone":
        exists = (
            qs.filter(client_phone=value).exists() or
            qs.filter(client_phone_alter=value).exists() or
            qs.filter(client_bussiness_phone=value).exists() or
            qs.filter(client_bussiness_phone_alter=value).exists()
        )
    elif field_type == "website":
        exists = qs.filter(client_bussiness_website=value).exists()

    return JsonResponse({"exists": exists})

def delete_client(request, client_id):
    if request.method == "POST":
        try:
            client = ClientRegister.objects.get(id=client_id)
            client.delete()
            return JsonResponse({"status": "success"})
        except ClientRegister.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Client not found"})
    return JsonResponse({"status": "error", "message": "Invalid request"})

def create_work(request, client_id):
    if request.method == "POST":
        client = ClientRegister.objects.get(id=client_id)
        comp = BusinessRegister_Details.objects.get(id=request.POST.get("comp_id"))

        # Create Work
        work = WorkRegister.objects.create(
            clientId=client,
            wcompId=comp,
            work_create_date=request.POST.get("work_create_date"),
            work_end_date=request.POST.get("work_end_date"),
            work_description=request.POST.get("work_description"),  # From textarea
            work_file=request.FILES.get("work_file"),
            work_status=1
        )

        # Get all selected tasks (checkbox + dynamic entries)
        task_names = request.POST.getlist("task_name")

        for task_name in task_names:
            if task_name.strip():

                # Try to fetch task from Work_Task model
                try:
                    task_obj = Work_Task.objects.get(task_name=task_name)
                    task_description = task_obj.task_description
                except Work_Task.DoesNotExist:
                    task_description = ""  # If manually added task and not in Work_Task

                # Create ClientTask record
                ClientTask_Register.objects.create(
                    cTcompId=comp,
                    client_Id=client,
                    work_Id=work,
                    task_name=task_name,
                    task_description=task_description,  # Saved here now
                    task_status=0,
                    task_create_date=request.POST.get("work_create_date")
                )

        client.work_reg_status = 1
        client.save()

        return JsonResponse({"status": "success"})

def registered_work(request):
    user_id = request.session.get('user_id')
    if not user_id or request.session.get('position') != 'Digital_Marketing_Head':
        return redirect('login')

    user = LogRegister_Details.objects.filter(id=user_id).first()
    employee = EmployeeRegister_Details.objects.filter(login=user).first()

    if not user or not employee:
        messages.error(request, 'Employee details not found')
        return redirect('login')

    comp_id = employee.company.id if employee.company else None

    clients = ClientRegister.objects.filter(compId_id=comp_id).order_by('-id')
    tasks = Work_Task.objects.filter(comp_taskid_id=comp_id).order_by('id')

    # ðŸ”¹ Fetch all registered works and their tasks
    works = WorkRegister.objects.filter(wcompId_id=comp_id).order_by('-id')
    for work in works:
        work.tasks = ClientTask_Register.objects.filter(work_Id=work).values_list('task_name', flat=True)

    context = {
        'head_name': employee.name,
        'employee': employee,
        'user': user,
        'clients': clients,
        'tasks': tasks,
        'works': works,
    }

    return render(request, "registered_work.html", context)

def edit_work(request, id):
    work = get_object_or_404(WorkRegister, id=id)

    if request.method == "POST":
        # Update work description
        work.work_description = request.POST.get("description")

        # Convert date strings to date objects
        start_str = request.POST.get("start_date")
        end_str = request.POST.get("end_date")

        if start_str:
            work.work_create_date = datetime.strptime(start_str, "%Y-%m-%d").date()
        if end_str:
            work.work_end_date = datetime.strptime(end_str, "%Y-%m-%d").date()
        
        # Update file if uploaded
        if request.FILES.get("work_file"):
            work.work_file = request.FILES["work_file"]

        work.save()

        # ðŸ”¹ Get tasks associated with this work
        tasks = list(ClientTask_Register.objects.filter(work_Id=work)
                     .values_list('task_name', flat=True))

        return JsonResponse({
            "status": "success",
            "start_date": work.work_create_date.strftime("%b. %#d, %Y") if work.work_create_date else "",
            "end_date": work.work_end_date.strftime("%b. %#d, %Y") if work.work_end_date else "",
            "tasks": tasks
        })


    return JsonResponse({"status": "failed"}, status=400)

def delete_work(request, work_id):
    if request.method == "POST":  # or "GET" depending on your setup
        work = get_object_or_404(WorkRegister, id=work_id)
        client = work.clientId  # Get the related client

        # Delete the work (this also cascades to ClientTask_Register if set)
        try:
            work.delete()  # This will also delete related ClientTask_Register
            # Update client's work_reg_status
            client.work_reg_status = 0
            client.save()
            return JsonResponse({"status": "success", "message": "Work deleted successfully."})
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)}, status=500)

        

        return JsonResponse({"status": "success"})

    return JsonResponse({"status": "failed"}, status=400)
    
def dm_employees_home(request):

    user_id = request.session.get('user_id')

    if not user_id:
        return redirect('login')  # not logged in

    try:
        user = LogRegister_Details.objects.get(id=user_id)
    except LogRegister_Details.DoesNotExist:
        return redirect('login')  # user deleted?

    # Now you can fetch employee details if needed
    employee = None
    if user.position != 'Admin':
        try:
            employee = EmployeeRegister_Details.objects.get(login=user)
        except EmployeeRegister_Details.DoesNotExist:
            employee = None

    return render(request, "dm_employees_home.html", {"user": user, "employee": employee,'head_name': employee.name})

def head_view_employees(request):

    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')

    user = LogRegister_Details.objects.get(id=user_id)
    employee = EmployeeRegister_Details.objects.get(login=user)

    business_id = request.session.get('company_id')
    business = BusinessRegister_Details.objects.get(id=business_id)

    #  SORT PARAMS
    sort = request.GET.get("sort", "")
    order = request.GET.get("order", "asc")
    q = request.GET.get('q', '').strip()
    per_page_param = request.GET.get('per_page', '10')   # keep string here
    page_number = request.GET.get('page', 1)

    # Base queryset
    qs = EmployeeRegister_Details.objects.filter(
        company=business
    ).select_related('department', 'designation')

    # Search filter
    if q:
        qs = qs.filter(
            models.Q(name__icontains=q) |
            models.Q(employee_code__icontains=q) |
            models.Q(email__icontains=q) |
            models.Q(department__name__icontains=q) |
            models.Q(designation__name__icontains=q)
        )

    #  APPLY SORTING
    if sort:
        if sort == "department":
            sort_field = "department__name"
        elif sort == "designation":
            sort_field = "designation__name"
        else:
            sort_field = sort

        if order == "desc":
            sort_field = "-" + sort_field

        qs = qs.order_by(sort_field)
    else:
        qs = qs.order_by("name")  # default
    # Handle per_page = ALL
    if per_page_param == "all":
        per_page = qs.count()    # show all rows
    else:
        per_page = int(per_page_param)

    paginator = Paginator(qs, per_page)
    page_obj = paginator.get_page(page_number)

    designations = DesignationRegister_Details.objects.filter(business=business, active_status=True)

    context = {
        'user': user,
        'business': business,
        'employees_page': page_obj,
        'q': q,
        'per_page': per_page_param,     
        'designations': designations,
        'head_name': employee.name,
        'sort': sort,
        'order': order,
    }
    return render(request, 'head_view_employees.html', context)

def head_allocate_employees(request):

    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')

    user = LogRegister_Details.objects.get(id=user_id)
    employee = EmployeeRegister_Details.objects.get(login=user)

    # FIX: Get company from session
    business_id = request.session.get("company_id")
    business = BusinessRegister_Details.objects.get(id=business_id)

    q = request.GET.get('q', '').strip()
    per_page = int(request.GET.get('per_page', 10))
    page_number = request.GET.get('page', 1)

    # Already allocated employee IDs
    allocated_ids = Allocation_Details.objects.values_list('allocatEmp_id', flat=True)

    # Unallocated Executives
    unallocated_qs = EmployeeRegister_Details.objects.filter(
        company=business,
        designation__dashboard_id='Executive'
    ).exclude(id__in=allocated_ids)\
     .select_related('department', 'designation')\
     .order_by('name')

    if q:
        unallocated_qs = unallocated_qs.filter(
            models.Q(name__icontains=q) |
            models.Q(employee_code__icontains=q) |
            models.Q(department__name__icontains=q)
        )

    paginator = Paginator(unallocated_qs, per_page)
    page_obj = paginator.get_page(page_number)

    # Team Leads with count
    team_leads = EmployeeRegister_Details.objects.filter(
        company=business,
        designation__dashboard_id='Team_Lead'
    ).order_by('name')

    tl_ids = [tl.id for tl in team_leads]
    counts = Allocation_Details.objects.filter(
        allocat_to_id__in=tl_ids
    ).values('allocat_to_id').annotate(count=models.Count('id'))

    counts_map = {c['allocat_to_id']: c['count'] for c in counts}

    team_leads_with_count = [
        {'tl': tl, 'count': counts_map.get(tl.id)}
        for tl in team_leads
        if counts_map.get(tl.id, 0) > 0
    ]

    context = {
        'user': user,
        'business': business,
        'unallocated_page': page_obj,
        'team_leads_with_count': team_leads_with_count,
        'q': q,
        'per_page': per_page,
        'head_name': employee.name,
    }
    return render(request, 'head_allocate_employees.html', context)

@require_POST
def head_api_allocate(request):

    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    user = LogRegister_Details.objects.get(id=user_id)

    # FIX: Use session company_id
    business_id = request.session.get("company_id")
    business = BusinessRegister_Details.objects.get(id=business_id)

    # Get employee ids list
    employee_ids = request.POST.getlist('employee_ids[]') or request.POST.get('employee_ids') or ''
    if isinstance(employee_ids, str):
        employee_ids = [s.strip() for s in employee_ids.split(',') if s.strip()]

    target_tl_id = request.POST.get('target_tl_id')
    if not employee_ids or not target_tl_id:
        return JsonResponse({'error': 'Missing parameters'}, status=400)

    try:
        target_tl = EmployeeRegister_Details.objects.get(
            id=target_tl_id,
            company=business,
            designation__dashboard_id='Team_Lead'
        )
    except EmployeeRegister_Details.DoesNotExist:
        return JsonResponse({'error': 'Invalid team lead'}, status=400)

    created = []
    errors = []

    with transaction.atomic():
        for eid in employee_ids:
            try:
                emp = EmployeeRegister_Details.objects.get(
                    id=eid,
                    company=business,
                    designation__dashboard_id='Executive'
                )
            except EmployeeRegister_Details.DoesNotExist:
                errors.append({'id': eid, 'error': 'Invalid executive'})
                continue

            # Skip already allocated
            if Allocation_Details.objects.filter(allocatEmp_id=emp).exists():
                errors.append({'id': eid, 'error': 'Already allocated'})
                continue

            Allocation_Details.objects.create(
                allocatEmp_id=emp,
                allocat_to=target_tl,
                allocate_status=1,
                allocation_date=timezone.now().date()
            )
            created.append(emp.id)

    return JsonResponse({'created': created, 'errors': errors, 'message': 'Allocation processed'})

def head_allocated_list(request):
    """Show allocated employees (company-wide)"""
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')

    user = LogRegister_Details.objects.get(id=user_id)
    employee = EmployeeRegister_Details.objects.get(login=user)

    # FIX: Fetch company using session
    business_id = request.session.get("company_id")
    business = BusinessRegister_Details.objects.get(id=business_id)

    q = request.GET.get('q', '').strip()
    per_page = int(request.GET.get('per_page', 10))
    page_number = request.GET.get('page', 1)

    allocations = Allocation_Details.objects.select_related(
        'allocatEmp_id__department',
        'allocatEmp_id__designation',
        'allocat_to__designation'
    ).filter(
        allocatEmp_id__company=business
    ).order_by('-allocation_date')

    if q:
        allocations = allocations.filter(
            models.Q(allocatEmp_id__name__icontains=q) |
            models.Q(allocat_to__name__icontains=q)
        )

    paginator = Paginator(allocations, per_page)
    page_obj = paginator.get_page(page_number)

    team_leads = EmployeeRegister_Details.objects.filter(
        company=business,
        designation__dashboard_id='Team_Lead'
    ).order_by('name')

    context = {
        'user': user,
        'business': business,
        'allocations_page': page_obj,
        'team_leads': team_leads,
        'q': q,
        'per_page': per_page,
        'head_name': employee.name,
    }
    return render(request, 'head_allocated_list.html', context)

@require_POST
def head_api_reallocate(request):

    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    user = LogRegister_Details.objects.get(id=user_id)

    # FIX: Fetch company via session
    business_id = request.session.get("company_id")
    business = BusinessRegister_Details.objects.get(id=business_id)

    employee_ids = request.POST.getlist('employee_ids[]') or request.POST.get('employee_ids') or ''
    if isinstance(employee_ids, str):
        employee_ids = [e.strip() for e in employee_ids.split(',') if e.strip()]

    target_tl_id = request.POST.get('target_tl_id')

    if not employee_ids or not target_tl_id:
        return JsonResponse({'error': 'Missing parameters'}, status=400)

    try:
        target_tl = EmployeeRegister_Details.objects.get(
            id=target_tl_id,
            company=business,
            designation__dashboard_id='Team_Lead'
        )
    except EmployeeRegister_Details.DoesNotExist:
        return JsonResponse({'error': 'Invalid team lead'}, status=400)

    updated = []
    errors = []

    with transaction.atomic():
        for eid in employee_ids:
            try:
                emp = EmployeeRegister_Details.objects.get(id=eid, company=business)
            except EmployeeRegister_Details.DoesNotExist:
                errors.append({'id': eid, 'error': 'Invalid employee'})
                continue

            allocation = Allocation_Details.objects.filter(allocatEmp_id=emp).first()
            if not allocation:
                errors.append({'id': eid, 'error': 'Not allocated yet'})
                continue

            allocation.allocat_to = target_tl
            allocation.allocate_status = 1
            allocation.allocation_date = timezone.now().date()
            allocation.save()

            updated.append(emp.id)

    return JsonResponse({
        'updated': updated,
        'errors': errors,
        'message': 'Re-allocation processed'
    })

@csrf_exempt
def update_employee_designation(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        emp_id = data.get('emp_id')
        designation_name = data.get('designation_name')

        try:
            emp = EmployeeRegister_Details.objects.get(id=emp_id)

            # ✅ Get existing or create new designation automatically
            desig, created = DesignationRegister_Details.objects.get_or_create(
                dashboard_id=designation_name,
                
                defaults={'name': designation_name,}  # optional: set display name same as dashboard_id
            )

            emp.designation = desig
            emp.save()

            return JsonResponse({'success': True})
        except EmployeeRegister_Details.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Employee not found'})

    return JsonResponse({'success': False, 'error': 'Invalid request'})
    
def head_myschedule(request):
    user_id = request.session.get('user_id')
    user = LogRegister_Details.objects.get(id=user_id)
    employee = EmployeeRegister_Details.objects.get(login=user)
    empschedule = EmployeeSchedule.objects.filter(emp_id=employee)
    return render(request, 'head_myschedule.html', {'emps': empschedule})

@csrf_exempt
def save_schedule(request):
    if request.method == "POST":
        try:
            user_id = request.session.get('user_id')
            user = LogRegister_Details.objects.get(id=user_id)
            employee = EmployeeRegister_Details.objects.get(login=user)
            EmployeeSchedule.objects.create(
                emp_id=employee,
                start_time=request.POST.get("start_time"),
                end_time=request.POST.get("end_time"),
                schedule_head=request.POST.get("schedule_head"),
                todo_content=request.POST.get("todo_content"),
                schedule_date=request.POST.get("schedule_date")
            )
            messages.success(request, "Schedule added successfully!")
            return redirect("head_myschedule")
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
            return redirect("head_myschedule")

def filter_today_schedule(request):
    if request.method == "GET":
        try:
            user_id = request.session.get('user_id')
            user = LogRegister_Details.objects.get(id=user_id)
            employee = EmployeeRegister_Details.objects.get(login=user)
            today = date.today()
            schedules = EmployeeSchedule.objects.filter(
                emp_id=employee,
                schedule_date=today
            )
            data = []
            for s in schedules:
                data.append({
                    "id": s.id,
                    "schedule_date": s.schedule_date.strftime("%Y-%m-%d"),
                    "start_time": s.start_time.strftime("%H:%M"),
                    "end_time": s.end_time.strftime("%H:%M"),
                    "schedule_head": s.schedule_head,
                    "todo_content": s.todo_content,
                    "schedule_status": s.schedule_status,
                })
            return JsonResponse({"status": "success", "data": data})
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)})

def filter_schedule_range(request):
    if request.method == "GET":
        try:
            start = request.GET.get("start_date")
            end = request.GET.get("end_date")
            if not start or not end:
                return JsonResponse({"status": "error", "message": "Missing dates"})
            start_date = datetime.strptime(start, "%Y-%m-%d").date()
            end_date = datetime.strptime(end, "%Y-%m-%d").date()
            user_id = request.session.get('user_id')
            user = LogRegister_Details.objects.get(id=user_id)
            employee = EmployeeRegister_Details.objects.get(login=user)
            schedules = EmployeeSchedule.objects.filter(
                emp_id=employee,
                schedule_date__range=[start_date, end_date]
            ).order_by("schedule_date", "start_time")
            data = []
            for s in schedules:
                data.append({
                    "id": s.id,
                    "schedule_date": s.schedule_date.strftime("%Y-%m-%d"),
                    "start_time": s.start_time.strftime("%H:%M"),
                    "end_time": s.end_time.strftime("%H:%M"),
                    "schedule_head": s.schedule_head,
                    "todo_content": s.todo_content,
                    "schedule_status": s.schedule_status,
                })
            return JsonResponse({"status": "success", "data": data})
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)})

@csrf_exempt
def update_schedule_status(request):
    if request.method == "POST":
        try:
            schedule_id = request.POST.get("id")
            checked = request.POST.get("checked")
            status_value = 1 if checked == "true" else 0
            obj = EmployeeSchedule.objects.get(id=schedule_id)
            obj.schedule_status = status_value
            obj.save()
            return JsonResponse({"status": "success", "new_status": status_value})
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)})

def get_schedule(request, id):
    schedule = EmployeeSchedule.objects.get(id=id)
    data = {
        "id": schedule.id,
        "schedule_date": schedule.schedule_date,
        "start_time": str(schedule.start_time),
        "end_time": str(schedule.end_time),
        "schedule_head": schedule.schedule_head,
        "todo_content": schedule.todo_content,
        "schedule_status": schedule.schedule_status,
    }
    return JsonResponse({"status": "success", "data": data})

def get_schedule(request, id):
    schedule = EmployeeSchedule.objects.get(id=id)
    data = {
        "id": schedule.id,
        "schedule_date": schedule.schedule_date,
        "start_time": str(schedule.start_time),
        "end_time": str(schedule.end_time),
        "schedule_head": schedule.schedule_head,
        "todo_content": schedule.todo_content,
        "schedule_status": schedule.schedule_status,
    }
    return JsonResponse({"status": "success", "data": data})

@csrf_exempt
def update_schedule(request, id):
    schedule = EmployeeSchedule.objects.get(id=id)

    schedule.schedule_date = request.POST.get("schedule_date")
    schedule.start_time = request.POST.get("start_time")
    schedule.end_time = request.POST.get("end_time")
    schedule.schedule_head = request.POST.get("schedule_head")
    schedule.todo_content = request.POST.get("todo_content")

    schedule.save()
    return JsonResponse({"status": "success"})

def delete_schedule(request, pk):
    if request.method == "POST":
        try:
            obj = EmployeeSchedule.objects.get(id=pk)
            obj.delete()
            return JsonResponse({"status": "success"})
        except EmployeeSchedule.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Not found"})
    return JsonResponse({"status": "invalid"})

def head_schemployee(request):
    user_id = request.session.get('user_id')
    user = LogRegister_Details.objects.get(id=user_id)
    employee = EmployeeRegister_Details.objects.get(login=user)
    company = employee.company
    department = employee.department
    empschedule = EmployeeSchedule.objects.filter(
        emp_id__company=company,
        emp_id__department=department,
        emp_id__designation__dashboard_id='Team_Lead'
    ).exclude(emp_id=employee).order_by('start_time')
    empl = EmployeeRegister_Details.objects.filter(
        company=company,
        department=department,
        verification_status=1,
        designation__dashboard_id='Team_Lead'
    ).exclude(login=user)
    return render(request, 'head_schemployee.html', {
        'emps': empschedule,
        'empl': empl
    })

def save_employee_schedule(request):
    if request.method == "POST":
        emp_id = request.POST.get("schedule_emp")
        start_time = request.POST.get("start_time")
        end_time = request.POST.get("end_time")
        schedule_head = request.POST.get("schedule_head")
        todo_content = request.POST.get("todo_content")
        schedule_date = request.POST.get("schedule_date")
        if not emp_id:
            messages.error(request, "Please select an employee.")
            return redirect('head_schemployee')
        try:
            employee = EmployeeRegister_Details.objects.get(id=emp_id)
            EmployeeSchedule.objects.create(
                emp_id=employee,
                start_time=start_time,
                end_time=end_time,
                schedule_head=schedule_head,
                todo_content=todo_content,
                schedule_date=schedule_date,
                schedule_status=0
            )
            messages.success(request, f"Schedule added successfully for {employee.name}!")
        except EmployeeRegister_Details.DoesNotExist:
            messages.error(request, "Employee not found!")
        return redirect("head_schemployee")
    return redirect("head_schemployee")

def filter_emptoday_schedule(request):
    if request.method == "GET":
        try:
            user_id = request.session.get('user_id')
            user = LogRegister_Details.objects.get(id=user_id)
            employee = EmployeeRegister_Details.objects.get(login=user)
            company = employee.company
            department = employee.department
            today = date.today()
            schedules = EmployeeSchedule.objects.filter(
                schedule_date=today,
                emp_id__company=company,
                emp_id__department=department,
                emp_id__designation__dashboard_id='Team_Lead'
            ).exclude(emp_id=employee).order_by('start_time')
            data = []
            for s in schedules:
                data.append({
                    "id": s.id,
                    "employee_name": s.emp_id.name,
                    "schedule_date": s.schedule_date.strftime("%Y-%m-%d"),
                    "start_time": s.start_time.strftime("%H:%M"),
                    "end_time": s.end_time.strftime("%H:%M"),
                    "schedule_head": s.schedule_head,
                    "todo_content": s.todo_content,
                    "schedule_status": s.schedule_status,
                })
            return JsonResponse({"status": "success", "data": data})
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)})

def filter_emp_schedule(request):
    try:
        emp_id = request.GET.get("emp_id")
        if not emp_id:
            return JsonResponse({"status": "error", "message": "Employee ID missing"})
        schedules = EmployeeSchedule.objects.filter(emp_id=emp_id).order_by("schedule_date", "start_time")
        data = []
        for s in schedules:
            data.append({
                "id": s.id,
                "schedule_date": s.schedule_date.strftime("%Y-%m-%d"),
                "start_time": s.start_time.strftime("%H:%M"),
                "end_time": s.end_time.strftime("%H:%M"),
                "schedule_head": s.schedule_head,
                "todo_content": s.todo_content,
                "schedule_status": s.schedule_status,
                "employee_name": s.emp_id.name,
            })
        return JsonResponse({"status": "success", "data": data})
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)})

def get_empschedule(request, id):
    sch = EmployeeSchedule.objects.get(id=id)
    return JsonResponse({
        "status": "success",
        "data": {
            "id": sch.id,
            "emp_id": sch.emp_id.id,
            "schedule_date": sch.schedule_date.strftime("%Y-%m-%d"),
            "start_time": sch.start_time.strftime("%H:%M"),
            "end_time": sch.end_time.strftime("%H:%M"),
            "schedule_head": sch.schedule_head,
            "todo_content": sch.todo_content,
        }
    })

def update_empschedule(request, id):
    sch = EmployeeSchedule.objects.get(id=id)
    if request.method == "POST":
        sch.emp_id_id = request.POST.get("emp_id")
        sch.schedule_date = request.POST.get("schedule_date")
        sch.start_time = request.POST.get("start_time")
        sch.end_time = request.POST.get("end_time")
        sch.schedule_head = request.POST.get("schedule_head")
        sch.todo_content = request.POST.get("todo_content")
        sch.save()
        return JsonResponse({"status": "success"})

def head_schefilter(request):
    user_id = request.session.get('user_id')
    user = LogRegister_Details.objects.get(id=user_id)
    employee = EmployeeRegister_Details.objects.get(login=user)
    company = employee.company
    department = employee.department
    today = date.today()
    empschedule = EmployeeSchedule.objects.filter(
        schedule_date=today,
        emp_id__company=company,
        emp_id__department=department,
        emp_id__designation__dashboard_id='Team_Lead'
        ).exclude(emp_id=employee).order_by("schedule_date", "start_time")
    empl = EmployeeRegister_Details.objects.filter(
        company=company,
        department=department,
        verification_status=1,
        designation__dashboard_id='Team_Lead'
        ).exclude(login=user)
    return render(request, 'head_schefilter.html', {'emps': empschedule, 'empl': empl})

def filter_schedules(request):
    try:
        emp_id = request.GET.get("emp_id")
        from_date = request.GET.get("from_date")
        to_date = request.GET.get("to_date")
        user_id = request.session.get('user_id')
        user = LogRegister_Details.objects.get(id=user_id)
        logged_employee = EmployeeRegister_Details.objects.get(login=user)
        schedules = EmployeeSchedule.objects.exclude(emp_id=logged_employee)
        # Filter by employee
        if emp_id:
            schedules = schedules.filter(emp_id_id=emp_id)
        # Filter by date range
        if from_date and to_date:
            schedules = schedules.filter(schedule_date__range=[from_date, to_date])
        schedules = schedules.order_by("schedule_date", "start_time")
        result = []
        for s in schedules:
            result.append({
                "schedule_date": s.schedule_date.strftime("%Y-%m-%d"),
                "start_time": s.start_time.strftime("%H:%M"),
                "end_time": s.end_time.strftime("%H:%M"),
                "schedule_head": s.schedule_head,
                "todo_content": s.todo_content,
                "employee_name": s.emp_id.name,
                "schedule_status": s.schedule_status
            })
        return JsonResponse({"status": "success", "data": result})
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)})

def head_myleave(request):
    user_id = request.session.get('user_id')
    user = LogRegister_Details.objects.get(id=user_id)
    employee = EmployeeRegister_Details.objects.get(login=user)
    empleave = EmployeeLeave.objects.filter(emp_id=employee).order_by("start_date")
    return render(request, 'head_myleave.html', {'empl': empleave})

def save_leave(request):
    if request.method == "POST":
        user_id = request.session.get('user_id')
        user = LogRegister_Details.objects.get(id=user_id)
        employee = EmployeeRegister_Details.objects.get(login=user)
        start_date = request.POST.get("leave_from_date")
        end_date = request.POST.get("leave_to_date")
        leave_type = request.POST.get("leave_type")
        leave_reason = request.POST.get("leave_for")
        leave_file = request.FILES.get("leave_file")
        # Convert to date objects
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()
        # Calculate no of days (inclusive)
        no_of_days = (end - start).days + 1
        leave_entry = EmployeeLeave(
            emp_id = employee,
            start_date = start,
            end_date = end,
            leave_type = leave_type,
            leave_reason = leave_reason,
            no_of_days = no_of_days,
            leave_status = 0,   # pending initially
            leave_apply_date = datetime.today().date(),
            leave_statuChange_date = None,
        )
        # Save file if exists
        if leave_file:
            leave_entry.leave_request_file = leave_file
        leave_entry.save()
        messages.success(request, "Leave Applied Successfully!")
        return redirect("head_myleave")
    return redirect("head_myleave")

def head_leaverequest(request):
    user_id = request.session.get('user_id')
    user = LogRegister_Details.objects.get(id=user_id)
    employee = EmployeeRegister_Details.objects.get(login=user)
    company = employee.company
    empleave = EmployeeLeave.objects.filter(emp_id__company=company).order_by("start_date")
    return render(request, 'head_leaverequest.html', {'empl': empleave})

def update_leave_status(request):
    if request.method == "POST":
        leave_id = request.POST.get("leave_id")
        action = request.POST.get("action")  # approve or reject
        try:
            leave = EmployeeLeave.objects.get(id=leave_id)
            if action == "approve":
                leave.leave_status = 1
            elif action == "reject":
                leave.leave_status = 2
            leave.leave_statuChange_date = timezone.now().date()
            leave.save()
            return JsonResponse({"status": "success"})
        except EmployeeLeave.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Leave not found"})
    return JsonResponse({"status": "error", "message": "Invalid request"})


     #my works

def admin_employees(request):
    user_id = request.session.get('user_id')

    try:
        user = LogRegister_Details.objects.get(id=user_id)
        business = BusinessRegister_Details.objects.get(login=user)

        context = {
            'user': user,
            'business': business,
            'owner_full_name': f"{business.owner_fname} {business.owner_lname}",
            'company_name': business.company_name,
        }

        return render(request, "admin_employees.html", context)

    except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
        messages.error(request, "User or business details not found")
        return redirect("login")


def employee_views(request):
    user_id = request.session.get('user_id')

    try:
        user = LogRegister_Details.objects.get(id=user_id)
        business = BusinessRegister_Details.objects.get(login=user)

        employees = EmployeeRegister_Details.objects.filter(
    company=business,
    active_status='Approved'
).order_by('-created_at')

        context = {
            'user': user,
            'business': business,
            'owner_full_name': f"{business.owner_fname} {business.owner_lname}",
            'company_name': business.company_name,
            'employees': employees,
        }
        
        return render(request, "employee_views.html", context)

    except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
        messages.error(request, "User or business details not found")
        return redirect("login")
    


def edit_employee(request):
    if request.method == "POST":
        emp_id = request.POST.get("employee_id")

        try:
            employee = EmployeeRegister_Details.objects.get(employee_code=emp_id)
        except EmployeeRegister_Details.DoesNotExist:
            messages.error(request, "Employee not found.")
            return redirect("employee_views")

        employee.address_line1 = request.POST.get("address_line1")
        employee.address_line2 = request.POST.get("address_line2")
        employee.address_line3 = request.POST.get("address_line3")
        employee.pin = request.POST.get("pin")
        employee.location = request.POST.get("location")
        employee.district = request.POST.get("district")
        employee.state = request.POST.get("state")

        employee.verification_status = False

        employee.save()

        messages.success(request, "Employee details updated successfully.")
        return redirect("employee_views")
    


def resigned(request):
    user_id = request.session.get('user_id')

    try:
        user = LogRegister_Details.objects.get(id=user_id)
        business = BusinessRegister_Details.objects.get(login=user)

        # Fetch resigned employees
        resigned_employees = EmployeeRegister_Details.objects.filter(active_status="Resigned")

        context = {
            'user': user,
            'business': business,
            'owner_full_name': f"{business.owner_fname} {business.owner_lname}",
            'company_name': business.company_name,
            'resigned_employees': resigned_employees,
        }

        return render(request, "resigned.html", context)

    except (LogRegister_Details.DoesNotExist, BusinessRegister_Details.DoesNotExist):
        messages.error(request, "User or business details not found")
        return redirect("login")


def update_employee(request):
    if request.method == "POST":
        
        emp_id = request.POST.get("employee_id")
        active_status = request.POST.get("active_status")

        employee = get_object_or_404(EmployeeRegister_Details, employee_code=emp_id)

        # ---- ACTIVE STATUS UPDATE (Approved/Pending/Resigned) ----
        if active_status:
            employee.active_status = active_status
            employee.save()
            messages.success(request, f"{employee.name} status changed to {active_status}")
            return redirect("employee_views")

        # Verification modal logic (if you keep it)
        employee.verification_status = True
        employee.save()

        return redirect("employee_views")



def re_approve(request):
    if request.method == "POST":
        
        emp_id = request.POST.get("employee_id")
        active_status = request.POST.get("active_status")

        employee = get_object_or_404(EmployeeRegister_Details, employee_code=emp_id)

        # ---- ACTIVE STATUS UPDATE (Approved/Pending/Resigned) ----
        if active_status:
            employee.active_status = active_status
            employee.save()
            messages.success(request, f"{employee.name} status changed to {active_status}")
            return redirect("resigned")

        # Verification modal logic (if you keep it)
        employee.verification_status = True
        employee.save()

        return redirect("resigned")


def allocated_lists(request):
    user_id = request.session.get('user_id')

    if not user_id:
        messages.error(request, "Please login first")
        return redirect("login")

    try:
        # Logged-in user
        user = LogRegister_Details.objects.get(id=user_id)

        # Business linked to user
        business = BusinessRegister_Details.objects.get(login=user)

        # Selected Team Lead from dropdown
        team_lead_id = request.GET.get('team_lead_id')

        # Base queryset (company-wide allocations)
        allocations = Allocation_Details.objects.select_related(
            'allocatEmp_id__designation',
            'allocat_to__designation'
        ).filter(
            allocatEmp_id__company=business
        )

        # Filter allocations when team lead selected
        if team_lead_id:
            allocations = allocations.filter(
                allocatEmp_id_id=team_lead_id
            )

        allocations = allocations.order_by('-allocation_date')

        # Team Leads for dropdown
        team_leads = EmployeeRegister_Details.objects.filter(
            company=business,
            designation__dashboard_id='Team_Lead'
        ).order_by('name')

        context = {
            'user': user,
            'business': business,
            'allocations': allocations,
            'team_leads': team_leads,
            'selected_team_lead': team_lead_id,
            'owner_full_name': f"{business.owner_fname} {business.owner_lname}",
            'company_name': business.company_name,
        }

        return render(request, "allocated_lists.html", context)

    except LogRegister_Details.DoesNotExist:
        messages.error(request, "User not found")
        return redirect("login")

    except BusinessRegister_Details.DoesNotExist:
        messages.error(request, "Business details not found")
        return redirect("login")



def employee_leaves(request):
    user_id = request.session.get('user_id')

    if not user_id:
        messages.error(request, "Please login first")
        return redirect("login")

    user = LogRegister_Details.objects.get(id=user_id)
    business = BusinessRegister_Details.objects.get(login=user)

    # ✅ All employees for dropdown (associates included)
    employees = EmployeeRegister_Details.objects.filter(
        company=business
    ).order_by('name')

    # ✅ Selected employee
    employee_id = request.GET.get('employee_id')

    leaves = None
    if employee_id:
        leaves = EmployeeLeave.objects.filter(
            emp_id_id=employee_id
        ).order_by('-leave_apply_date')

    return render(request, 'employee_leaves.html', {
        'user': user,
        'business': business,
        'employees': employees,
        'leaves': leaves,
        'selected_employee': employee_id,
        'owner_full_name': f"{business.owner_fname} {business.owner_lname}",
        'company_name': business.company_name,
    })
