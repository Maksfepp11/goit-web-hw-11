import unittest
import sys
import os
from unittest.mock import MagicMock
from sqlalchemy.orm import Session

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models import Contact
from schemas import ContactBase
from crud import get_contacts, create_contact, get_contact, remove_contact


class TestContacts(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.session = MagicMock(spec=Session)

    def test_get_contacts(self):
        contacts = [Contact(), Contact(), Contact()]
        self.session.query().offset().limit().all.return_value = contacts
        result = get_contacts(skip=0, limit=10, db=self.session)
        self.assertEqual(result, contacts)

    def test_get_contact_found(self):
        contact = Contact(id=1, first_name="Maks")
        self.session.query().filter().first.return_value = contact
        result = get_contact(contact_id=1, db=self.session)
        self.assertEqual(result, contact)

    def test_create_contact(self):
        body = ContactBase(
            first_name="Maks", 
            last_name="F", 
            email="maks@test.com", 
            phone="123456",
            birthday="2000-01-01"
        )
        result = create_contact(body=body, db=self.session)
        self.assertEqual(result.first_name, body.first_name)
        self.assertTrue(self.session.add.called)

    def test_remove_contact(self):
        contact = Contact(id=1)
        self.session.query().filter().first.return_value = contact
        result = remove_contact(contact_id=1, db=self.session)
        self.assertEqual(result, contact)
        self.assertTrue(self.session.delete.called)

if __name__ == '__main__':
    unittest.main()