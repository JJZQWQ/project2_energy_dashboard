import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class HourlySocJob {
    public static class HourlySocMapper extends Mapper<Object, Text, Text, Text> {
        private final Text outKey = new Text();
        private final Text outValue = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.BatteryRecord record = CsvUtils.parseBattery(value.toString());
            if (record == null) {
                return;
            }
            outKey.set(String.format(java.util.Locale.US, "%02d", record.hourOfDay));
            outValue.set(Double.toString(record.soc));
            context.write(outKey, outValue);
        }
    }

    public static class HourlySocReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            double sum = 0;
            int count = 0;
            for (Text value : values) {
                sum += Double.parseDouble(value.toString());
                count++;
            }
            if (count > 0) {
                outValue.set(CsvUtils.format2(sum / count) + "\t" + count);
                context.write(key, outValue);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("HourlySocJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "hourly soc statistics");
        job.setJarByClass(HourlySocJob.class);
        job.setMapperClass(HourlySocMapper.class);
        job.setReducerClass(HourlySocReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_hourly_soc", "record_hour", "avg_soc", "record_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

