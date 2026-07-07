import java.io.IOException;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.SQLException;
import java.util.StringJoiner;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.mapreduce.JobContext;
import org.apache.hadoop.mapreduce.OutputCommitter;
import org.apache.hadoop.mapreduce.OutputFormat;
import org.apache.hadoop.mapreduce.RecordWriter;
import org.apache.hadoop.mapreduce.TaskAttemptContext;

public class MySqlOutputFormat<K, V> extends OutputFormat<K, V> {
    static final String JDBC_URL = "energy.mysql.jdbc.url";
    static final String JDBC_USER = "energy.mysql.jdbc.user";
    static final String JDBC_PASSWORD = "energy.mysql.jdbc.password";
    static final String TABLE = "energy.mysql.table";
    static final String COLUMNS = "energy.mysql.columns";
    static final String BATCH_SIZE = "energy.mysql.batch.size";

    @Override
    public RecordWriter<K, V> getRecordWriter(TaskAttemptContext context) throws IOException {
        return new MySqlRecordWriter<>(context.getConfiguration());
    }

    @Override
    public void checkOutputSpecs(JobContext context) throws IOException {
        Configuration conf = context.getConfiguration();
        require(conf, JDBC_URL);
        require(conf, JDBC_USER);
        require(conf, TABLE);
        require(conf, COLUMNS);
    }

    @Override
    public OutputCommitter getOutputCommitter(TaskAttemptContext context) {
        return new NoOpOutputCommitter();
    }

    static void configure(Configuration conf, String jdbcUrl, String user, String password, String table, String[] columns) {
        conf.set(JDBC_URL, jdbcUrl);
        conf.set(JDBC_USER, user);
        conf.set(JDBC_PASSWORD, password);
        conf.set(TABLE, table);
        conf.setStrings(COLUMNS, columns);
        conf.setInt(BATCH_SIZE, 500);
    }

    static void truncateTable(String jdbcUrl, String user, String password, String table) throws SQLException {
        loadDriver();
        try (Connection connection = DriverManager.getConnection(jdbcUrl, user, password);
             java.sql.Statement statement = connection.createStatement()) {
            statement.executeUpdate("TRUNCATE TABLE " + table);
        }
    }

    static void loadDriver() {
        try {
            Class.forName("com.mysql.cj.jdbc.Driver");
        } catch (ClassNotFoundException ignored) {
            try {
                Class.forName("com.mysql.jdbc.Driver");
            } catch (ClassNotFoundException ignoredAgain) {
                // DriverManager can still locate JDBC 4 drivers through ServiceLoader.
            }
        }
    }

    private static void require(Configuration conf, String key) throws IOException {
        if (conf.get(key, "").trim().isEmpty()) {
            throw new IOException("Missing MySQL output config: " + key);
        }
    }

    private static class MySqlRecordWriter<K, V> extends RecordWriter<K, V> {
        private final Connection connection;
        private final PreparedStatement statement;
        private final String[] columns;
        private final int batchSize;
        private int pending = 0;

        MySqlRecordWriter(Configuration conf) throws IOException {
            try {
                loadDriver();
                this.columns = conf.getStrings(COLUMNS);
                String sql = buildInsertSql(conf.get(TABLE), columns);
                this.connection = DriverManager.getConnection(
                    conf.get(JDBC_URL),
                    conf.get(JDBC_USER),
                    conf.get(JDBC_PASSWORD, "")
                );
                this.connection.setAutoCommit(false);
                this.statement = connection.prepareStatement(sql);
                this.batchSize = conf.getInt(BATCH_SIZE, 500);
            } catch (SQLException exc) {
                throw new IOException("Failed to open MySQL writer", exc);
            }
        }

        @Override
        public void write(K key, V value) throws IOException {
            String[] fields = toFields(key, value);
            if (fields.length != columns.length) {
                throw new IOException(
                    "MySQL output column mismatch. expected=" + columns.length
                        + ", actual=" + fields.length
                        + ", row=" + String.join("\t", fields)
                );
            }
            try {
                for (int i = 0; i < fields.length; i++) {
                    statement.setString(i + 1, fields[i]);
                }
                statement.addBatch();
                pending++;
                if (pending >= batchSize) {
                    flush();
                }
            } catch (SQLException exc) {
                throw new IOException("Failed to write MySQL row", exc);
            }
        }

        @Override
        public void close(TaskAttemptContext context) throws IOException {
            try {
                flush();
                statement.close();
                connection.close();
            } catch (SQLException exc) {
                throw new IOException("Failed to close MySQL writer", exc);
            }
        }

        private void flush() throws SQLException {
            if (pending == 0) {
                return;
            }
            statement.executeBatch();
            connection.commit();
            pending = 0;
        }

        private static String buildInsertSql(String table, String[] columns) {
            StringJoiner columnJoiner = new StringJoiner(", ");
            StringJoiner valueJoiner = new StringJoiner(", ");
            for (String column : columns) {
                columnJoiner.add(column);
                valueJoiner.add("?");
            }
            return "INSERT INTO " + table + " (" + columnJoiner + ") VALUES (" + valueJoiner + ")";
        }

        private static String[] toFields(Object key, Object value) {
            String valueText = value == null ? "" : value.toString();
            if (valueText.isEmpty()) {
                return new String[] {key == null ? "" : key.toString()};
            }
            String keyText = key == null ? "" : key.toString();
            String row = keyText.isEmpty() ? valueText : keyText + "\t" + valueText;
            return row.split("\t", -1);
        }
    }

    private static class NoOpOutputCommitter extends OutputCommitter {
        @Override
        public void setupJob(JobContext jobContext) {
        }

        @Override
        public void setupTask(TaskAttemptContext taskContext) {
        }

        @Override
        public boolean needsTaskCommit(TaskAttemptContext taskContext) {
            return false;
        }

        @Override
        public void commitTask(TaskAttemptContext taskContext) {
        }

        @Override
        public void abortTask(TaskAttemptContext taskContext) {
        }
    }
}
