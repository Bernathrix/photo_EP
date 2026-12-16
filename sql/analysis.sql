SELECT engine,status,count(*) AS total FROM decision GROUP BY engine,status;
SELECT engine,resource,sum(finish-start) AS minutes,
       round(100.0*sum(finish-start)/660,2) AS load_pct
FROM operation GROUP BY engine,resource;
SELECT d.id,d.ready,o.due,o.due-d.ready AS spare
FROM decision d JOIN orders o ON d.id=o.id
WHERE d.engine='python' AND d.status='OK' ORDER BY spare,d.id;
SELECT a.engine,a.id,b.id FROM operation a JOIN operation b
ON a.engine=b.engine AND a.resource=b.resource AND a.id<b.id
WHERE a.start<b.finish AND b.start<a.finish;
