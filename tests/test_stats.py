import unittest
import xml.etree.ElementTree as ET
from scripts.update_stats import summarise, render

def repo(name,language='Python',private=False,fork=False,owner='Multimedia-Zauber',stars=1,forks=2):
    return dict(name=name,language=language,private=private,fork=fork,owner={'login':owner},stargazers_count=stars,forks_count=forks)

class StatsTests(unittest.TestCase):
    def test_public_only(self):
        s=summarise([repo('project'),repo('private',private=True),repo('fork',fork=True),repo('Multimedia-Zauber'),repo('other',owner='Other')],'Multimedia-Zauber')
        self.assertEqual(s,{'repositories':1,'stars':1,'forks':2,'languages':[('Python',1)]})
    def test_language_counts(self):
        s=summarise([repo('a','Python'),repo('b','Python'),repo('c','JavaScript'),repo('d',None)],'Multimedia-Zauber')
        self.assertEqual(s['repositories'],4)
        self.assertEqual(s['languages'],[('Python',2),('JavaScript',1),('Unclassified',1)])
    def test_aggregate_other(self):
        s=summarise([repo(str(i),str(i)) for i in range(10)],'Multimedia-Zauber')
        self.assertEqual(len(s['languages']),8)
        self.assertEqual(s['languages'][-1],('Other',3))
    def test_empty_and_xml_escape(self):
        for s in [summarise([],'Multimedia-Zauber'),summarise([repo('a','<script>')],'Multimedia-Zauber')]:
            svg=render(s)
            ET.fromstring(svg)
            self.assertNotIn('<script>',svg)
            self.assertIn('Primary languages',svg)
    def test_checked_in_assets(self):
        for file in ['assets/banner.svg','assets/technologies.svg','assets/stats.svg']:
            ET.parse(file)

if __name__=='__main__':
    unittest.main()
