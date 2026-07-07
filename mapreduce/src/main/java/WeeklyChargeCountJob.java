import java.io.IOException;
import java.text.ParseException;
import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.Locale;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.IntWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class WeeklyChargeCountJob {
    public static class WeeklyMapper extends Mapper<Object, Text, Text, IntWritable> {
        private static final IntWritable ONE = new IntWritable(1);
        private final Text outKey = new Text();
        private final SimpleDateFormat format = new SimpleDateFormat("yyyy-MM-dd", Locale.US);

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.SessionRecord record = CsvUtils.parseSession(value.toString());
            if (record == null || record.created.length() < 10) {
                return;
            }
            try {
                Calendar calendar = Calendar.getInstance(Locale.US);
                calendar.setFirstDayOfWeek(Calendar.MONDAY);
                calendar.setMinimalDaysInFirstWeek(4);
                calendar.setTime(format.parse(record.created.substring(0, 10)));
                outKey.set(calendar.get(Calendar.YEAR) + "-W" + String.format(Locale.US, "%02d", calendar.get(Calendar.WEEK_OF_YEAR)));
            } catch (ParseException ex) {
                return;
            }
            context.write(outKey, ONE);
        }
    }

    public static class WeeklyReducer extends Reducer<Text, IntWritable, Text, IntWritable> {
        @Override
        protected void reduce(Text key, Iterable<IntWritable> values, Context context) throws IOException, InterruptedException {
            int count = 0;
            for (IntWritable value : values) {
                count += value.get();
            }
            context.write(key, new IntWritable(count));
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("WeeklyChargeCountJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "weekly charge count statistics");
        job.setJarByClass(WeeklyChargeCountJob.class);
        job.setMapperClass(WeeklyMapper.class);
        job.setCombinerClass(WeeklyReducer.class);
        job.setReducerClass(WeeklyReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(IntWritable.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_weekly_charge_counts", "charge_week", "charge_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

