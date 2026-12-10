import os
import tempfile
import unittest
from datetime import date

TEMP_DB = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
TEMP_DB.close()
os.environ['BACK2YOU_DATABASE'] = TEMP_DB.name
os.environ['BACK2YOU_SECRET_KEY'] = 'test-only-secret-key'

import app as webapp
from database import get_db_connection
from werkzeug.security import generate_password_hash


class Back2YouWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        webapp.app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
        connection = get_db_connection()
        connection.execute("INSERT INTO users(name,email,password_hash,role) VALUES(?,?,?,?)", ('Campus Admin','admin@example.edu',generate_password_hash('password-12345'),'admin'))
        connection.commit(); connection.close()

    @classmethod
    def tearDownClass(cls):
        try: os.unlink(TEMP_DB.name)
        except OSError: pass

    def setUp(self):
        self.client = webapp.app.test_client()

    def token(self):
        with self.client.session_transaction() as sess:
            return sess.get('_csrf_token')

    def signup(self, name, email):
        self.client.get('/signup')
        return self.client.post('/signup', data={'_csrf_token':self.token(),'name':name,'email':email,'password':'student-pass-123'})

    def login(self,email,password):
        self.client.get('/login')
        return self.client.post('/login',data={'_csrf_token':self.token(),'email':email,'password':password},follow_redirects=True)

    def create_report(self, status, name, description):
        path='/report/'+status.lower()
        self.client.get(path)
        return self.client.post(path,data={'_csrf_token':self.token(),'item_name':name,'category':'Electronics','location':'Central Library','date':date.today().isoformat(),'description':description},follow_redirects=True)

    def test_complete_reporting_claim_and_return_workflow(self):
        self.signup('A Student','a@example.edu')
        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get('user_id'),None)
        self.login('a@example.edu','student-pass-123')
        self.create_report('lost','Blue headphones','blue wireless headphones with silver case')
        dashboard=self.client.get('/dashboard')
        self.assertIn(b'pending',dashboard.data)
        public=self.client.get('/')
        self.assertNotIn(b'Blue headphones',public.data)

        # Admin approves the lost report first.
        self.client.post('/logout',data={'_csrf_token':self.token()})
        self.login('admin@example.edu','password-12345')
        conn=get_db_connection(); lost_id=conn.execute('SELECT report_id FROM reports').fetchone()[0]; conn.close()
        self.client.post(f'/admin/reports/{lost_id}/review',data={'_csrf_token':self.token(),'action':'approved','note':'Reviewed'})
        self.client.post('/logout',data={'_csrf_token':self.token()})

        # A second student reports a found item, which is separately moderated.
        self.signup('B Student','b@example.edu')
        self.login('b@example.edu','student-pass-123')
        self.create_report('found','Blue headphones','blue wireless headphones in silver case')
        self.client.post('/logout',data={'_csrf_token':self.token()})
        self.login('admin@example.edu','password-12345')
        conn=get_db_connection(); found_id=conn.execute("SELECT report_id FROM reports WHERE status='FOUND'").fetchone()[0]; conn.close()
        self.client.post(f'/admin/reports/{found_id}/review',data={'_csrf_token':self.token(),'action':'approved'})
        self.client.post('/logout',data={'_csrf_token':self.token()})

        response=self.client.get(f'/matches/{lost_id}')
        self.assertIn(b'possible matches',response.data.lower())
        self.assertIn(b'similarity points',response.data)

        self.login('a@example.edu','student-pass-123')
        self.client.post(f'/item/{found_id}/claim',data={'_csrf_token':self.token(),'message':'I can identify my blue headphones and their unique case marks.'})
        self.client.post('/logout',data={'_csrf_token':self.token()})
        self.login('admin@example.edu','password-12345')
        conn=get_db_connection(); claim_id=conn.execute('SELECT claim_id FROM claims').fetchone()[0]; conn.close()
        self.client.post(f'/admin/claims/{claim_id}/review',data={'_csrf_token':self.token(),'action':'approved'})
        conn=get_db_connection()
        status=conn.execute('SELECT report_status FROM reports WHERE report_id=?',(found_id,)).fetchone()[0]
        history=conn.execute('SELECT count(*) FROM report_status_history WHERE report_id=?',(found_id,)).fetchone()[0]
        conn.close()
        self.assertEqual(status,'resolved')
        self.assertGreaterEqual(history,3)
        self.assertEqual(self.client.get('/admin').status_code,200)

    def test_security_and_search_access(self):
        self.assertEqual(self.client.get('/admin').status_code,302)
        self.client.get('/signup')
        bad=self.client.post('/signup',data={'name':'X','email':'x@example.edu','password':'student-pass-123'})
        self.assertEqual(bad.status_code,400)
        self.signup('Student','x@example.edu')
        conn=get_db_connection(); role=conn.execute("SELECT role FROM users WHERE email='x@example.edu'").fetchone()[0]; conn.close()
        self.assertEqual(role,'user')
        result=self.login('x@example.edu','wrong-password')
        self.assertIn(b'Incorrect email or password',result.data)
        with self.client.session_transaction() as sess:
            self.assertNotIn('user_id',sess)


if __name__ == '__main__':
    unittest.main(verbosity=2)
