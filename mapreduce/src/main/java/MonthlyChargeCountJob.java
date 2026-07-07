import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.IntWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class MonthlyChargeCountJob {
    public static class MonthlyMapper extends Mapper<Object, Text, Text, IntWritable> {
        private static final IntWritable ONE = new IntWritable(1);
        private final Text outKey = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.SessionRecord record = CsvUtils.parseSession(value.toString());
            if (record == null || record.created.length() < 7) {
                return;
            }
            outKey.set(record.created.substring(0, 7));
            context.write(outKey, ONE);
        }
    }

    public static class MonthlyReducer extends Reducer<Text, IntWritable, Text, IntWritable> {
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
            System.err.println(JobOutputs.usage("MonthlyChargeCountJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "monthly charge count statistics");
        job.setJarByClass(MonthlyChargeCountJob.class);
        job.setMapperClass(MonthlyMapper.class);
        job.setCombinerClass(MonthlyReducer.class);
        job.setReducerClass(MonthlyReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(IntWritable.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_monthly_charge_counts", "charge_month", "charge_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

