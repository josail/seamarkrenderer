/* Info:DE
   Seezeichen im Testgebiet Wattenmeer NL bis Rügen (53,2-55,1 N, 6,4-13,3 O), Rechteck um die Testkacheln aus
   ~/projekte/jrender_test/testkacheln.txt. Aufruf aus seamarkrenderer/:
   python3 ~/projekte/jrender_test/werkzeuge/overpass.py volumes/query/overpass-api-testgebiet.ql volumes/osm/xapi.osm

   Info:EN
   Seamarks in the test area Dutch Wadden Sea to Rügen (53.2-55.1 N, 6.4-13.3 E), rectangle around the test tiles of
   ~/projekte/jrender_test/testkacheln.txt. Call from seamarkrenderer/:
   python3 ~/projekte/jrender_test/werkzeuge/overpass.py volumes/query/overpass-api-testgebiet.ql volumes/osm/xapi.osm */
[out:xml][timeout:300][bbox:53.2,6.4,55.1,13.3];
(rel['seamark:type'];>;way['seamark:type'];>;node['seamark:type'];);
out meta;
