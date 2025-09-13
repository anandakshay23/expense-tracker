from flask import request
from flask_restful import Resource
from marshmallow import ValidationError
from app.models.user import User
from app.schemas.user_schema import user_schema, users_schema, user_update_schema
from app.utils.database import db


class UserListResource(Resource):
    def get(self):
        """Get all users with optional pagination"""
        try:
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 10, type=int)
            
            # Limit per_page to prevent overload
            per_page = min(per_page, 100)
            
            users = User.query.paginate(
                page=page, 
                per_page=per_page, 
                error_out=False
            )
            
            return {
                'users': users_schema.dump(users.items),
                'pagination': {
                    'page': page,
                    'pages': users.pages,
                    'per_page': per_page,
                    'total': users.total
                }
            }, 200
            
        except Exception as e:
            return {'error': 'Failed to retrieve users', 'message': str(e)}, 500
    
    def post(self):
        """Create a new user"""
        try:
            json_data = request.get_json()
            if not json_data:
                return {'error': 'No input data provided'}, 400
            
            # Validate input
            user_data = user_schema.load(json_data)
            
            # Check if user already exists
            existing_user = User.query.filter(
                (User.username == user_data.username) | 
                (User.email == user_data.email)
            ).first()
            
            if existing_user:
                return {'error': 'User with this username or email already exists'}, 409
            
            # Create new user
            db.session.add(user_data)
            db.session.commit()
            
            return {
                'message': 'User created successfully',
                'user': user_schema.dump(user_data)
            }, 201
            
        except ValidationError as err:
            return {'error': 'Validation failed', 'messages': err.messages}, 400
        except Exception as e:
            db.session.rollback()
            return {'error': 'Failed to create user', 'message': str(e)}, 500


class UserResource(Resource):
    def get(self, user_id):
        """Get a specific user by ID"""
        try:
            user = User.query.get_or_404(user_id)
            return {'user': user_schema.dump(user)}, 200
        except Exception as e:
            return {'error': 'User not found'}, 404
    
    def put(self, user_id):
        """Update a specific user"""
        try:
            user = User.query.get_or_404(user_id)
            json_data = request.get_json()
            
            if not json_data:
                return {'error': 'No input data provided'}, 400
            
            # Validate input
            update_data = user_update_schema.load(json_data)
            
            # Check for conflicts if username or email is being updated
            if 'username' in update_data or 'email' in update_data:
                query = User.query.filter(User.id != user_id)
                if 'username' in update_data:
                    query = query.filter(User.username == update_data['username'])
                if 'email' in update_data:
                    query = query.filter(User.email == update_data['email'])
                
                if query.first():
                    return {'error': 'Username or email already exists'}, 409
            
            # Update user fields
            for field, value in update_data.items():
                setattr(user, field, value)
            
            db.session.commit()
            
            return {
                'message': 'User updated successfully',
                'user': user_schema.dump(user)
            }, 200
            
        except ValidationError as err:
            return {'error': 'Validation failed', 'messages': err.messages}, 400
        except Exception as e:
            db.session.rollback()
            return {'error': 'Failed to update user', 'message': str(e)}, 500
    
    def delete(self, user_id):
        """Delete a specific user"""
        try:
            user = User.query.get_or_404(user_id)
            db.session.delete(user)
            db.session.commit()
            
            return {'message': 'User deleted successfully'}, 200
            
        except Exception as e:
            db.session.rollback()
            return {'error': 'Failed to delete user', 'message': str(e)}, 500