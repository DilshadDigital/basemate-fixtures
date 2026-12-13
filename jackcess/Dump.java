import com.healthmarketscience.jackcess.*;
import com.healthmarketscience.jackcess.complex.*;
import com.healthmarketscience.jackcess.query.Query;
import java.io.*;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;

/** Writes the user tables (CSV, file order), relationships, saved queries and attachments of a database: Dump <db> <out-dir>. */
public class Dump {
  static String text(Object v) {
    if (v == null) return "";
    if (v instanceof Boolean b) return b ? "1" : "0";
    if (v instanceof LocalDateTime d) return d.format(DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss"));
    if (v instanceof BigDecimal n) return n.toPlainString();
    return v.toString();
  }

  static String csv(String s) {
    return '"' + s.replace("\"", "\"\"") + '"';
  }

  static PrintWriter file(File dir, String name) throws IOException {
    return new PrintWriter(new OutputStreamWriter(new FileOutputStream(new File(dir, name)), StandardCharsets.UTF_8));
  }

  public static void main(String[] a) throws Exception {
    File dir = new File(a[1]);
    dir.mkdirs();
    try (Database db = new DatabaseBuilder(new File(a[0])).setReadOnly(true).open()) {
      db.setDateTimeType(DateTimeType.LOCAL_DATE_TIME);
      PrintWriter files = file(dir, "attachments.txt");
      for (String name : db.getTableNames()) {
        Table t = db.getTable(name);
        List<String> head = new ArrayList<>();
        for (Column c : t.getColumns()) if (c.getType() != DataType.COMPLEX_TYPE) head.add(c.getName());
        try (PrintWriter w = file(dir, name + ".csv")) {
          w.println(String.join(",", head.stream().map(Dump::csv).toList()));
          for (Row r : t) {
            w.println(String.join(",", head.stream().map(h -> csv(text(r.get(h)))).toList()));
            for (Column c : t.getColumns()) {
              if (c.getType() == DataType.COMPLEX_TYPE && c.getComplexInfo().getType() == ComplexDataType.ATTACHMENT)
                for (Attachment f : r.getForeignKey(c.getName()).getAttachments())
                  files.println(name + " " + r.get(head.get(0)) + " " + c.getName() + " " + f.getFileName() + " " + f.getFileData().length
                      + " " + new String(f.getFileData(), StandardCharsets.UTF_8).hashCode());
            }
          }
        }
      }
      files.close();
      List<String> rel = new ArrayList<>();
      for (Relationship r : db.getRelationships())
        rel.add(r.getFromTable().getName() + "." + r.getFromColumns().get(0).getName() + " -> " + r.getToTable().getName() + "." + r.getToColumns().get(0).getName()
            + (r.hasReferentialIntegrity() ? " enforced" : "") + (r.cascadeUpdates() ? " cascade-update" : "") + (r.cascadeDeletes() ? " cascade-delete" : ""));
      Collections.sort(rel);
      try (PrintWriter w = file(dir, "relationships.txt")) { rel.forEach(w::println); }
      try (PrintWriter w = file(dir, "queries.txt")) {
        for (Query q : db.getQueries()) w.println("== " + q.getName() + " [" + q.getType() + "]\n" + q.toSQLString());
      }
    }
  }
}
